"""Disposable real process/file recovery backend; no arbitrary tool arguments."""
import hashlib
import json
import os
import secrets
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import httpx

from .sentinel import ACTIONS, FAULTS, PolicyDenied

GOOD_CONFIG=b'{"accept_orders":true}\n'
BAD_CONFIG=b'{"accept_orders":false}\n'


def digest(data):
    return hashlib.sha256(data).hexdigest()


class ProcessSandbox:
    backend='owned-process'

    def __init__(self, root: Path, fault: str):
        if fault not in FAULTS: raise ValueError('unsupported fault')
        self.root=root.resolve()
        self.root.mkdir(exist_ok=False)
        self.path=self.root/'orders.db'
        self.db=sqlite3.connect(self.path,timeout=1)
        self.db.executescript("CREATE TABLE state(revision INTEGER NOT NULL);"
                              "INSERT INTO state VALUES(0);"
                              "CREATE TABLE orders(id TEXT PRIMARY KEY,cents INTEGER NOT NULL,status TEXT NOT NULL);"
                              "INSERT INTO orders VALUES('existing-order',4200,'accepted');")
        self.db.commit()
        (self.root/'release.txt').write_bytes(b'v2\n' if fault=='bad_release' else b'v1\n')
        (self.root/'config.json').write_bytes(BAD_CONFIG if fault=='bad_config' else GOOD_CONFIG)
        if fault!='unrecoverable': (self.root/'dependency.ready').write_bytes(b'ready\n')
        self.stalled=fault=='stalled'
        self.process=None
        self.token=secrets.token_urlsafe(32)
        self.client=httpx.Client(timeout=3,trust_env=False,follow_redirects=False,
                                 headers={'Authorization':'Bearer '+self.token})
        try: self._start()
        except BaseException:
            self.close()
            raise

    def _start(self):
        ready=self.root/'ready.json'
        ready.unlink(missing_ok=True)
        # The worker receives no provider credentials or model-supplied arguments.
        env={k:v for k,v in os.environ.items() if k.upper() in {'SYSTEMROOT','WINDIR','PATH','TEMP','TMP','HOME','USERPROFILE'}}
        env['SENTINEL_WORKER_TOKEN']=self.token
        # Windows venv python.exe is a redirector: its Popen PID can differ
        # from the actual Python worker. The worker needs only the stdlib.
        # Start the base interpreter directly without site packages, retaining
        # strict Popen/readiness/HTTP PID identity checks.
        interpreter = getattr(sys, '_base_executable', sys.executable)
        cmd=[interpreter,'-S','-m','src.process_worker',str(self.root)]
        if self.stalled: cmd.append('--stalled')
        self.process=subprocess.Popen(cmd,cwd=Path(__file__).resolve().parent.parent,env=env,
                                      stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        deadline=time.monotonic()+6
        while time.monotonic()<deadline:
            if self.process.poll() is not None: raise RuntimeError('worker exited during startup')
            if ready.is_file():
                try:
                    info=json.loads(ready.read_text(encoding='ascii'))
                except (PermissionError, FileNotFoundError):
                    # Windows may briefly hold the just-renamed readiness file.
                    # Keep the original deadline; never accept an unverified PID.
                    time.sleep(0.025)
                    continue
                if info['pid']!=self.process.pid or not 0<info['port']<65536: raise RuntimeError('invalid readiness')
                self.url='http://127.0.0.1:'+str(info['port'])
                if self._worker_health()['pid']!=self.process.pid: raise RuntimeError('worker identity mismatch')
                return
            time.sleep(0.025)
        raise TimeoutError('worker readiness timeout')

    def _stop_worker(self):
        p=self.process
        if p is None: return
        if p.poll() is None:
            p.terminate()
            try: p.wait(timeout=2)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait(timeout=2)
        if p.poll() is None: raise RuntimeError('owned worker still alive')
        self.process=None

    def close(self):
        try: self._stop_worker()
        finally:
            self.client.close()
            self.db.close()

    def existing_orders(self):
        return tuple(self.db.execute("SELECT id,cents,status FROM orders WHERE id NOT LIKE 'probe-%' ORDER BY id"))

    def _worker_health(self):
        r=self.client.get(self.url+'/health')
        r.raise_for_status()
        return r.json()

    def health(self):
        return self.client.get(self.url+'/health').status_code

    def submit(self,ident,cents):
        r=self.client.post(self.url+'/orders',json={'id':ident,'cents':cents})
        return {'http_status':r.status_code,'status':r.json().get('status')}

    def observe(self):
        h=self._worker_health()
        if self.process is None or h['pid']!=self.process.pid or self.process.poll() is not None:
            raise RuntimeError('owned worker identity lost')
        release=(self.root/'release.txt').read_text(encoding='ascii').strip()
        if release not in ('v1','v2','v3') or h['release']!=release: raise RuntimeError('release identity mismatch')
        config=digest((self.root/'config.json').read_bytes())
        code=digest(Path(__file__).with_name('release_'+release+'.py').read_bytes())
        if h['config_sha256']!=config or h['release_sha256']!=code: raise RuntimeError('loaded bytes mismatch')
        return {'revision':self.db.execute('SELECT revision FROM state').fetchone()[0],
                'http_status':200,'backend':self.backend,'worker_pid':h['pid'],
                'release':release,'release_sha256':code,'config_sha256':config,
                'known_good_release':'v1','known_good_release_sha256':digest(Path(__file__).with_name('release_v1.py').read_bytes()),
                'rollback_available':release!='v1',
                'config_checksum_ok':config==digest(GOOD_CONFIG),'queue_lag':h['queue_lag'],
                'queue_consumer_running':h['queue_consumer_running'],
                'dependency_available':h['dependency_available']}

    def _replace(self, name, data):
        # Fixed filenames within the freshly created sandbox only.
        temp=self.root/(name+'.next')
        with temp.open('xb') as f: f.write(data)
        temp.replace(self.root/name)

    def apply(self, action, expected_revision):
        if action not in ACTIONS or type(expected_revision) is not int: raise PolicyDenied('invalid action')
        before=self.observe()
        if before['revision']!=expected_revision: raise PolicyDenied('stale state')
        if not before['dependency_available']: raise PolicyDenied('required dependency unavailable')
        if (action=='rollback_release' and before['release']=='v1') or (action=='restore_config' and before['config_checksum_ok']):
            return {'changed':False,'revision':expected_revision}
        old=self.process
        self._stop_worker()
        if action=='rollback_release': self._replace('release.txt',b'v1\n')
        elif action=='restore_config': self._replace('config.json',GOOD_CONFIG)
        elif action=='restart': self.stalled=False
        self._start()
        after=self.observe()
        if old.poll() is None: raise RuntimeError('old worker did not exit')
        with self.db:
            self.db.execute('UPDATE state SET revision=revision+1 WHERE revision=?',(expected_revision,))
        return {'changed':True,'revision':expected_revision+1,'backend':self.backend,
                'worker_pid_before':before['worker_pid'],'worker_pid_after':after['worker_pid'],
                'old_worker_exited':old.poll() is not None,
                'release_before':before['release'],'release_after':after['release'],
                'release_sha256_before':before['release_sha256'],'release_sha256_after':after['release_sha256'],
                'config_sha256_before':before['config_sha256'],'config_sha256_after':after['config_sha256']}
