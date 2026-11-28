"""Child-owned loopback order service, not a production service."""
import argparse
import hashlib
import importlib
import json
import os
import queue
import secrets
import sqlite3
import threading
from contextlib import closing
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from .sentinel import strict_pairs, PolicyDenied

RELEASES = {'v1': 'src.release_v1', 'v2': 'src.release_v2', 'v3': 'src.release_v3'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--stalled', action='store_true')
    args = parser.parse_args()
    root = args.root
    token = os.environ.pop('SENTINEL_WORKER_TOKEN')
    release = (root/'release.txt').read_text(encoding='ascii').strip()
    module = importlib.import_module(RELEASES[release])
    release_hash = hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest()
    config = (root/'config.json').read_bytes()
    config_hash = hashlib.sha256(config).hexdigest()
    settings = json.loads(config)
    accept = settings['accept_orders'] is True
    adjustment = settings.get('price_adjustment_cents', 0)
    capacity = settings.get('queue_capacity', 32)
    if type(adjustment) is not int or not -1000 <= adjustment <= 1000:
        raise ValueError('invalid price adjustment')
    if type(capacity) is not int or not 1 <= capacity <= 128:
        raise ValueError('invalid queue capacity')
    jobs = queue.Queue(maxsize=capacity)

    def consume():
        while True:
            ident, cents, done, result = jobs.get()
            try:
                if (root/'dependency.ready').is_file():
                    with closing(sqlite3.connect(root/'orders.db', timeout=1)) as db, db:
                        db.execute('INSERT INTO orders VALUES (?,?,?)',
                                   (ident, module.order_cents(cents)+adjustment, 'accepted' if accept else 'rejected'))
                result.append(200)
            except sqlite3.Error:
                result.append(409)
            finally:
                done.set()
                jobs.task_done()

    # Fault injection: HTTP is alive, but its queue consumer is not started.
    consumer = None
    if not args.stalled:
        consumer = threading.Thread(target=consume, daemon=True)
        consumer.start()

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(2)
        def log_message(self, *args): pass
        def reply(self, code, obj):
            data = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(data)
        def authorized(self):
            if not secrets.compare_digest(self.headers.get('Authorization','').encode(), ('Bearer '+token).encode()):
                self.reply(403, {'error':'denied'})
                return False
            return True
        def do_GET(self):
            if not self.authorized(): return
            if self.path != '/health':
                self.reply(404, {'error':'not found'}); return
            self.reply(200, {'status':'ok','pid':os.getpid(),'release':release,
                             'release_sha256':release_hash,'config_sha256':config_hash,
                             'queue_lag':jobs.qsize(),
                             'queue_consumer_running':consumer is not None and consumer.is_alive(),
                             'dependency_available':(root/'dependency.ready').is_file()})
        def do_POST(self):
            if not self.authorized(): return
            if self.path != '/orders':
                self.reply(404, {'error':'not found'}); return
            try:
                size = int(self.headers.get('Content-Length','0'))
                if not 0 < size <= 1024 or self.headers.get('Transfer-Encoding'): raise ValueError()
                obj = json.loads(self.rfile.read(size), object_pairs_hook=strict_pairs)
                if not isinstance(obj,dict) or set(obj)!={'id','cents'}: raise ValueError()
                ident,cents=obj['id'],obj['cents']
                if not isinstance(ident,str) or not ident.startswith('probe-') or len(ident)>64 or type(cents) is not int or not 0<cents<=100000: raise ValueError()
            except (ValueError,TypeError,TimeoutError,PolicyDenied):
                self.reply(400, {'error':'invalid order'}); return
            done,result=threading.Event(),[]
            try: jobs.put_nowait((ident,cents,done,result))
            except queue.Full:
                self.reply(503, {'error':'queue full'}); return
            # Deliberate false acknowledgment in the stalled scenario.
            if args.stalled:
                self.reply(200, {'status':'accepted'}); return
            if not done.wait(2):
                self.reply(503, {'error':'worker timeout'}); return
            self.reply(result[0], {'status':'accepted' if result[0]==200 else 'rejected'})

    with HTTPServer(('127.0.0.1',0), Handler) as server:
        ready=root/'ready.tmp'
        ready.write_text(json.dumps({'port':server.server_port,'pid':os.getpid()}), encoding='ascii')
        ready.replace(root/'ready.json')
        server.serve_forever(poll_interval=0.05)


if __name__=='__main__':
    main()
