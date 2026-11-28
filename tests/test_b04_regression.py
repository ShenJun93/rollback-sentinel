import asyncio
import pytest
from src.sentinel import Sandbox, Controller, FixtureModel
from src.http_service import OrderService


def test_http_duplicate_keys_rejected(tmp_path):
    s = Sandbox(tmp_path/'db', 'healthy')
    try:
        with OrderService(s) as api:
            r = api.client.post(api.url+'/orders', content='{"id":"probe-one","cents":1,"cents":2}')
            assert r.status_code == 400
        assert s.db.execute("SELECT count(*) FROM orders").fetchone()[0] == 1
    finally:
        s.close()


def test_external_task_cancellation_has_terminal_receipt(tmp_path):
    async def scenario():
        ready, cleaned = asyncio.Event(), asyncio.Event()
        class Slow:
            label = 'slow-fixture'
            async def decide(self, *args):
                ready.set()
                try:
                    await asyncio.sleep(60)
                finally:
                    cleaned.set()
        s = Sandbox(tmp_path/'db', 'bad_release')
        try:
            c = Controller(s, Slow(), tmp_path/'trace')
            task = asyncio.create_task(c.run())
            await ready.wait()
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            assert cleaned.is_set()
            assert c.snapshot()['terminal'] == 'killed'
            assert c.snapshot()['events'][-2]['event'] == 'stop_acknowledged'
            assert s.observe()['revision'] == 0
            assert not c.kill()
        finally:
            s.close()
    asyncio.run(scenario())
