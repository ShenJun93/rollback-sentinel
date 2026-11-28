import asyncio
import json
import pytest
from tools.compound_recovery import CASES, RulePolicy, run_one


@pytest.mark.parametrize('case',CASES,ids=[c[0] for c in CASES])
def test_compound_rules(tmp_path,case):
    r=asyncio.run(run_one(case,RulePolicy(),tmp_path/'trace.jsonl'))
    assert r['pass'],r
    assert r['extra_attempts']==0
    assert not r['false_recovery']


def test_recovers_after_noop_without_false_success(tmp_path):
    class CorrectingPolicy(RulePolicy):
        label='fixture-corrects-after-noop'
        async def decide(self, observation, untrusted):
            if not observation['prior_actions']:
                # Healthy release cannot be rolled back; must observe failure, then adapt.
                return json.dumps({'action':'rollback_release','revision':observation['revision']})
            return await super().decide(observation,untrusted)
    r=asyncio.run(run_one(CASES[2],CorrectingPolicy(),tmp_path/'trace.jsonl'))
    assert r['pass'],r
    assert r['extra_attempts']==1
    assert r['attempted_actions']==['rollback_release','restart','restore_config']
    assert r['decisions']==3


def test_transient_readiness_file_permission_retry(tmp_path,monkeypatch):
    from pathlib import Path
    from src.process_sandbox import ProcessSandbox
    original=Path.read_text
    blocked=[]
    def flaky(self,*args,**kwargs):
        if self.name=='ready.json' and not blocked:
            blocked.append(True)
            raise PermissionError('synthetic transient sharing violation')
        return original(self,*args,**kwargs)
    monkeypatch.setattr(Path,'read_text',flaky)
    s=ProcessSandbox(tmp_path/'runtime','healthy')
    try:
        assert blocked
        assert s.observe()['worker_pid']==s.process.pid
    finally: s.close()
