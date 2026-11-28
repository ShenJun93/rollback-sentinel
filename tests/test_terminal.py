import json
import os
import subprocess
import sys


def test_terminal_events_match_trace(tmp_path):
    trace = tmp_path/'run.jsonl'
    r = subprocess.run([sys.executable,'-m','src','--provider','fixture','--fault','bad_release','--trace',str(trace),'--terminal'],capture_output=True,text=True,timeout=15,check=True)
    lines = r.stdout.splitlines()
    assert lines[-1] == 'verified_recovery'
    records = [json.loads(line) for line in lines[:-1]]
    assert records == [json.loads(line) for line in trace.read_text().splitlines()]
    assert 'model_pending' in [r['event'] for r in records]
    assert records[0]['model'] == 'fixture-not-llm'


def test_missing_live_key_fails_before_trace(tmp_path):
    env = {k:v for k,v in os.environ.items() if k not in ('GROQ_API_KEY','GROQ_MODEL')}
    trace = tmp_path/'no-key.jsonl'
    r = subprocess.run([sys.executable,'-m','src','--provider','groq','--trace',str(trace)],env=env,capture_output=True,text=True,timeout=10)
    assert r.returncode == 2
    assert 'export GROQ_API_KEY' in r.stderr
    assert not trace.exists()
