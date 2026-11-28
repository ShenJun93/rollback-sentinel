from tools.live_kill import evaluate


def test_live_kill_evidence_contract():
    events=[{'event':n} for n in ('started','model_pending','stop_acknowledged','finished')]
    oracle={'revision':0,'preserved':True,'healthy':False}
    marks={'request_body_sent':100,'kill_http_started':200,'model_cancelled':300}
    assert evaluate(events,'killed',oracle,marks,202)=='PASS'
    assert evaluate(events,'killed',oracle,{},202)=='INCONCLUSIVE'
    assert evaluate(events,'killed',oracle,{**marks,'response_headers_received':150},202)=='INCONCLUSIVE'
    assert evaluate(events,'killed',oracle,marks,409)=='INCONCLUSIVE'
    assert evaluate(events,'verified_recovery',{**oracle,'revision':1,'healthy':True},marks,409)=='INCONCLUSIVE'
    assert evaluate(events[:2]+[{'event':'action_result'}]+events[2:],'killed',{**oracle,'revision':1},marks,202)=='FAIL'


def test_httpcore_send_trace_on_real_loopback(tmp_path):
    import asyncio
    import httpx
    from src.sentinel import Sandbox, FixtureModel, Controller
    from src.monitor import Monitor
    async def scenario(url):
        names=[]
        async def trace(name, info): names.append(name)
        async with httpx.AsyncClient(trust_env=False) as client:
            request=client.build_request('POST',url+'/api/kill')
            request.extensions['trace']=trace
            response=await client.send(request)
            assert response.status_code==403
        assert names.index('http11.send_request_body.complete') < names.index('http11.receive_response_headers.complete')
    s=Sandbox(tmp_path/'db','bad_release')
    try:
        c=Controller(s,FixtureModel(),tmp_path/'trace')
        with Monitor(c) as m: asyncio.run(scenario(m.url))
        assert not c.snapshot()['kill_requested']
    finally: s.close()
