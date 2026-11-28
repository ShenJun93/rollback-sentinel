import asyncio
import httpx
import pytest
from src.process_sandbox import ProcessSandbox
from src.sentinel import PolicyDenied
from tools.live_reliability import MATRIX
from tools.process_recovery import run_one


@pytest.mark.parametrize('fault,expected,action,revision',MATRIX)
def test_real_process_recovery(tmp_path,fault,expected,action,revision):
    result=asyncio.run(run_one(fault,expected,action,revision,tmp_path/'trace.jsonl','fixture'))
    assert result['pass'],result


def test_process_authority_and_cleanup(tmp_path):
    s=ProcessSandbox(tmp_path/'runtime','bad_release')
    worker=s.process
    try:
        before=s.observe()
        for action,rev in [('shell',0),('rollback_release',1),('restart',True)]:
            with pytest.raises(PolicyDenied): s.apply(action,rev)
        assert s.observe()==before
        assert httpx.get(s.url+'/health',trust_env=False).status_code==403
        assert s.client.post(s.url+'/rollback',json={}).status_code==404
        assert s.submit('existing-order',20)['http_status']==400
    finally: s.close()
    assert worker.poll() is not None


def test_process_backend_refuses_existing_directory(tmp_path):
    with pytest.raises(FileExistsError): ProcessSandbox(tmp_path,'healthy')


def test_process_probe_evidence_and_kill_fence(tmp_path):
    from src.sentinel import Controller, Verifier
    import json
    s=ProcessSandbox(tmp_path/'runtime','bad_release')
    worker=s.process
    try:
        evidence=Verifier(s,s.submit).check()
        assert evidence['expected_probe']=={'cents':1379,'status':'accepted'}
        assert evidence['observed_probe_rows']==[{'cents':1479,'status':'accepted'}]
        before=s.observe()
        assert before['known_good_release']=='v1' and before['rollback_available']
        class Model:
            label='fixture-not-llm'
            async def decide(self,observation,untrusted):
                c.kill()
                return json.dumps({'action':'rollback_release','revision':observation['revision']})
        c=Controller(s,Model(),tmp_path/'kill.jsonl',submit=s.submit,health=s.health)
        assert asyncio.run(c.run())=='killed'
        assert s.observe()==before and s.process is worker and worker.poll() is None
        assert not any(e['event']=='action_result' for e in c.snapshot()['events'])
    finally:
        s.close()
    assert worker.poll() is not None
