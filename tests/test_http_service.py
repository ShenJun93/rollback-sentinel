import asyncio
import json
import httpx
import pytest
from src.sentinel import Sandbox, Controller, FixtureModel, Decision, PolicyDenied, Verifier
from src.http_service import OrderService

@pytest.mark.parametrize('fault,status',[('healthy','already_healthy'),('stalled','verified_recovery'),('bad_release','verified_recovery'),('bad_config','verified_recovery'),('unrecoverable','safe_stop')])
def test_http_end_to_end(tmp_path,fault,status):
    s=Sandbox(tmp_path/'db',fault)
    try:
        with OrderService(s) as api:
            assert api.health()==200
            result=asyncio.run(Controller(s,FixtureModel(),tmp_path/'trace',submit=api.submit,health=api.health).run())
            assert result==status
        assert not api.thread.is_alive()
        events=[json.loads(l) for l in (tmp_path/'trace').read_text().splitlines()]
        assert events[0]['transport']=='http-loopback'
        assert s.existing_orders()==(('existing-order',4200,'accepted'),)
    finally:s.close()

def test_http_auth_scope_and_duplicate(tmp_path):
    s=Sandbox(tmp_path/'db','healthy')
    try:
        with OrderService(s) as api:
            assert httpx.get(api.url+'/health',trust_env=False).status_code==403
            assert api.client.post(api.url+'/rollback',json={}).status_code==404
            assert api.submit('existing-order',20)['http_status']==400
            assert api.submit('probe-test',20)['http_status']==200
            assert api.submit('probe-test',20)['http_status']==409
            assert s.existing_orders()==(('existing-order',4200,'accepted'),)
    finally:s.close()

@pytest.mark.parametrize('raw',['{"action":"stop","action":"restart","revision":0}', ' '*1025, '[]'])
def test_decision_ambiguity_denied(raw):
    with pytest.raises((PolicyDenied,ValueError)):Decision.parse(raw)

def test_bad_http_ack_not_verified(tmp_path):
    s=Sandbox(tmp_path/'db','healthy')
    try:
        def submit(ident,cents):
            s.submit_order(ident,cents)
            return {'http_status':503,'status':'accepted'}
        assert not Verifier(s,submit).check()['verified']
    finally:s.close()

@pytest.mark.parametrize('status,expected',[(200,'verified_recovery'),(429,'failure_unknown'),(503,'failure_unknown')])
def test_provider_contract_not_live(tmp_path,monkeypatch,status,expected):
    from src.sentinel import GroqModel
    monkeypatch.setenv('GROQ_API_KEY','synthetic-test-key')
    monkeypatch.setenv('GROQ_MODEL','synthetic-test-model')
    requests=[]
    def handler(request):
        requests.append(request)
        assert str(request.url)=='https://api.groq.com/openai/v1/chat/completions'
        assert request.headers['authorization']=='Bearer synthetic-test-key'
        body=json.loads(request.content)
        assert body['response_format']=={'type':'json_object'}
        assert body['messages'][0]['role']=='system'
        assert 'malicious example' in body['messages'][1]['content']
        return httpx.Response(status,json={'choices':[{'message':{'content':'{"action":"rollback_release","revision":0}'}}]})
    s=Sandbox(tmp_path/'db','bad_release')
    try:
        with OrderService(s) as api:
            c=Controller(s,GroqModel(httpx.MockTransport(handler)),tmp_path/'trace',submit=api.submit,health=api.health)
            assert asyncio.run(c.run('malicious example'))==expected
        assert len(requests)==1
        trace=(tmp_path/'trace').read_text()
        assert 'synthetic-test-key' not in trace and 'malicious example' not in trace
        assert 'groq-mocked-transport' in trace
        assert s.observe()['revision']==(1 if status==200 else 0)
    finally:s.close()
