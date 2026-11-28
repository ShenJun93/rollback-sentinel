import asyncio
import re
import threading
import httpx
from src.monitor import Monitor
from src.sentinel import Controller, Sandbox, FixtureModel


def control_headers(url):
    page = httpx.get(url, trust_env=False)
    assert page.status_code == 200
    token = re.search(r"const token='([^']+)'", page.text).group(1)
    return {'Origin':url, 'X-Sentinel-Control':token}


def test_monitor_external_stop_pending_model(tmp_path):
    async def scenario():
        ready, cleaned = asyncio.Event(), asyncio.Event()
        class Slow:
            label='slow-fixture'
            async def decide(self,*args):
                ready.set()
                try: await asyncio.sleep(60)
                finally: cleaned.set()
        s=Sandbox(tmp_path/'db','bad_release')
        try:
            c=Controller(s,Slow(),tmp_path/'trace')
            with Monitor(c) as m:
                h=await asyncio.to_thread(control_headers,m.url)
                task=asyncio.create_task(c.run())
                await ready.wait()
                before=(await asyncio.to_thread(httpx.get,m.url+'/api/status',trust_env=False)).json()
                assert before['terminal'] is None and before['events'][-1]['event']=='model_pending'
                r=await asyncio.to_thread(httpx.post,m.url+'/api/kill',headers=h,trust_env=False)
                assert r.status_code==202
                assert await asyncio.wait_for(task,2)=='killed'
                assert cleaned.is_set()
                after=(await asyncio.to_thread(httpx.get,m.url+'/api/status',trust_env=False)).json()
                assert after['terminal']=='killed' and after['kill_requested']
                assert after['events'][-2]['event']=='stop_acknowledged'
                assert not any(e['event']=='action_result' for e in after['events'])
                assert s.observe()['revision']==0
                assert (await asyncio.to_thread(httpx.post,m.url+'/api/kill',headers=h,trust_env=False)).status_code==409
            assert not m.thread.is_alive()
        finally:s.close()
    asyncio.run(scenario())


def test_control_requires_token_and_origin(tmp_path):
    s=Sandbox(tmp_path/'db','bad_release')
    try:
        c=Controller(s,FixtureModel(),tmp_path/'trace')
        with Monitor(c) as m:
            h=control_headers(m.url)
            for headers in ({}, {'Origin':m.url}, {**h,'Origin':'https://other.example'}, {**h,'Host':'other.example'}):
                assert httpx.post(m.url+'/api/kill',headers=headers,trust_env=False).status_code==403
            assert httpx.post(m.url+'/api/kill',headers=h,content='x',trust_env=False).status_code==403
            assert httpx.get(m.url+'/api/status',headers={'Host':'other.example'},trust_env=False).status_code==403
            assert httpx.post(m.url+'/api/run',headers=h,trust_env=False).status_code==404
            assert not c.snapshot()['kill_requested']
            assert asyncio.run(c.run())=='verified_recovery'
            assert c.snapshot()['terminal']=='verified_recovery'
    finally:s.close()


def test_stop_before_start(tmp_path):
    s=Sandbox(tmp_path/'db','bad_release')
    try:
        c=Controller(s,FixtureModel(),tmp_path/'trace')
        assert c.kill()
        assert asyncio.run(c.run())=='killed'
        assert s.observe()['revision']==0
        assert [e['event'] for e in c.snapshot()['events']]==['started','stop_acknowledged','finished']
    finally:s.close()


def test_stop_waits_for_admitted_action(tmp_path):
    s=Sandbox(tmp_path/'db','bad_release')
    try:
        c=Controller(s,FixtureModel(),tmp_path/'trace')
        admitted=threading.Event(); stop_started=threading.Event(); ack=threading.Event()
        original=s.apply
        def wrapped(*args):
            admitted.set()
            assert stop_started.wait(1)
            # Request started, but cannot be acknowledged while admission lock held.
            assert not ack.wait(.05)
            return original(*args)
        s.apply=wrapped
        def stopper():
            assert admitted.wait(1)
            stop_started.set()
            c.kill();ack.set()
        original_emit=c.emit
        def emit(event,**fields):
            if event=='action_result': assert ack.wait(1)
            return original_emit(event,**fields)
        c.emit=emit
        worker=threading.Thread(target=stopper);worker.start()
        result=asyncio.run(c.run());worker.join(2)
        assert ack.is_set()
        # Commit before acknowledgment is permitted; no duplicate effects.
        events=c.snapshot()['events']
        assert len([e for e in events if e['event']=='action_result'])==1
        assert s.observe()['revision']==1
        assert result=='killed'
    finally:s.close()
