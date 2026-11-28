import asyncio
import json
import pytest
from src.process_sandbox import ProcessSandbox
from src.sentinel import FixtureModel
from src.watchdog import Watchdog
from tools.watchdog_demo import scenario


@pytest.mark.parametrize('faults',[('bad_release','bad_config'),('unrecoverable',),()])
def test_autonomous_watchdog(tmp_path,faults):
    s=ProcessSandbox(tmp_path/'runtime','healthy')
    try:
        r=asyncio.run(scenario(s,FixtureModel(),tmp_path/'evidence',faults))
        assert r['pass'],r
    finally:s.close()


def test_healthy_never_calls_model_and_stop(tmp_path):
    class NeverModel:
        label='fixture-never-call'
        async def decide(self,*args): raise AssertionError('healthy invoked model')
    s=ProcessSandbox(tmp_path/'runtime','healthy')
    try:
        w=Watchdog(s,NeverModel(),tmp_path/'out',checks=4,interval=0.1)
        assert asyncio.run(w.run())=='watch_window_complete'
        assert w.incidents==0
        w2=Watchdog(s,NeverModel(),tmp_path/'stop',checks=4)
        w2.stop()
        assert asyncio.run(w2.run())=='stopped'
        assert not any(x['event']=='watch_probe' for x in w2.events)
    finally:s.close()


def test_unavailable_dependency_fences_all_recovery_actions(tmp_path):
    from src.sentinel import ACTIONS, PolicyDenied
    s=ProcessSandbox(tmp_path/'runtime','unrecoverable')
    try:
        before=s.observe()
        for action in ACTIONS:
            with pytest.raises(PolicyDenied,match='dependency'):
                s.apply(action,before['revision'])
        assert s.observe()==before
    finally: s.close()


def test_stop_during_model_prevents_next_recovery(tmp_path):
    s=ProcessSandbox(tmp_path/'runtime','bad_release')
    async def run():
        entered=asyncio.Event()
        class PendingModel:
            label='fixture-pending'
            async def decide(self,*args):
                entered.set()
                await asyncio.sleep(30)
        w=Watchdog(s,PendingModel(),tmp_path/'stop',checks=4)
        task=asyncio.create_task(w.run())
        try:
            await asyncio.wait_for(entered.wait(),timeout=5)
            w.stop()
            assert await asyncio.wait_for(task,timeout=5)=='stopped'
            assert w.incidents==1
            rows=[json.loads(x) for x in (tmp_path/'stop'/'incident-01.jsonl').read_bytes().splitlines()]
            assert rows[-1]['status']=='killed'
            assert not any(x['event']=='action_result' for x in rows)
        finally:
            if not task.done():
                task.cancel()
                await asyncio.gather(task,return_exceptions=True)
    try:
        before=s.observe()
        asyncio.run(run())
        assert s.observe()==before
    finally: s.close()
