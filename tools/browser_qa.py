"""Optional browser integration QA. Requires Playwright and a Chromium installation.
The test model deliberately waits; this is not a live AI run.
"""
import asyncio
import os
import queue
import tempfile
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright
from src.sentinel import Controller, Sandbox, FixtureModel
from src.http_service import OrderService
from src.monitor import Monitor

class SlowFixture:
    label='slow-fixture-not-llm'
    async def decide(self, *args):
        await asyncio.sleep(60)
        return await FixtureModel().decide(*args)

def run_case(browser, mode, out):
    ready=queue.Queue(); closed=threading.Event(); result=queue.Queue()
    trace=out/f'b03-browser-{mode}.jsonl'
    if trace.exists(): raise FileExistsError(trace)
    def worker():
        try:
            with tempfile.TemporaryDirectory() as d:
                s=Sandbox(Path(d)/'orders.db','bad_release')
                try:
                    with OrderService(s) as service:
                        c=Controller(s,SlowFixture() if mode=='kill' else FixtureModel(),trace,submit=service.submit,health=service.health)
                        with Monitor(c) as monitor:
                            ready.put(monitor.url)
                            status=asyncio.run(c.run())
                            result.put((status,s.observe()['revision']))
                            closed.wait(20)
                finally:s.close()
        except BaseException as e: result.put(e)
    t=threading.Thread(target=worker,daemon=True);t.start()
    try:
        url=ready.get(timeout=5)
        page=browser.new_page(viewport={'width':1200,'height':900}); errors=[]
        page.on('pageerror',lambda exc: errors.append(str(exc)))
        page.goto(url)
        if mode=='kill':
            page.locator('#events').get_by_text('observation',exact=True).wait_for(timeout=5000)
            page.locator('#kill').click()
            expected='killed'
        else:expected='verified_recovery'
        page.wait_for_function('(v)=>document.querySelector("#status").textContent===v',arg=expected,timeout=5000)
        assert result.get(timeout=5)==(expected,0 if mode=='kill' else 1)
        assert page.locator('#kill').is_disabled()
        assert not errors,errors
        page.screenshot(path=str(out/f'b03-browser-{mode}.png'),full_page=True)
        page.set_viewport_size({'width':390,'height':844})
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        page.close()
        print(f'{mode}: PASS browser status={expected}; mobile overflow=none; page errors=0')
    finally:
        closed.set();t.join(timeout=5)

if __name__=='__main__':
    out=Path('evidence');out.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox'])
        try:
            run_case(browser,'success',out);run_case(browser,'kill',out)
        finally:browser.close()
