import asyncio
import json
import httpx
from src.sentinel import Controller, GroqModel, Sandbox


def test_live_adapter_feedback_after_noop(tmp_path, monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY', 'synthetic-key')
    monkeypatch.setenv('GROQ_MODEL', 'openai/gpt-oss-120b')
    calls = []
    def handler(request):
        body = json.loads(request.content)
        obs = json.loads(body['messages'][1]['content'])['observation']
        assert body['reasoning_effort'] == 'low'
        assert body['include_reasoning'] is False
        assert obs['business_verification']['verified'] is False
        assert obs['business_verification']['correct_business_value'] is False
        assert 'fault' not in obs
        calls.append(obs)
        if len(calls) == 1:
            assert obs['prior_actions'] == []
            action = 'restart'
        else:
            assert obs['prior_actions'] == [{'action':'restart','changed':False,'revision':0}]
            assert 'restart' not in obs['remaining_actions']
            action = 'rollback_release'
        return httpx.Response(200, json={'choices':[{'message':{'content':json.dumps({'action':action})}}]})
    sandbox = Sandbox(tmp_path/'db','bad_release')
    try:
        controller = Controller(sandbox, GroqModel(httpx.MockTransport(handler)), tmp_path/'trace')
        assert asyncio.run(controller.run()) == 'verified_recovery'
        assert len(calls) == 2
        assert sandbox.existing_orders() == (('existing-order',4200,'accepted'),)
    finally:
        sandbox.close()


def test_live_adapter_binds_observed_revision_and_rejects_state_change(tmp_path, monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY', 'synthetic-key')
    monkeypatch.setenv('GROQ_MODEL', 'openai/gpt-oss-120b')
    sandbox = Sandbox(tmp_path/'db','bad_release')
    def handler(request):
        # Concurrent update after observation, before model result.
        with sandbox.db:
            sandbox.db.execute('UPDATE state SET revision=1')
        return httpx.Response(200, json={'choices':[{'message':{'content':'{"action":"rollback_release"}'}}]})
    try:
        c=Controller(sandbox,GroqModel(httpx.MockTransport(handler)),tmp_path/'trace')
        assert asyncio.run(c.run())=='safe_stop'
        assert sandbox.observe()['revision']==1
        assert sandbox.observe()['release']=='v2'
        assert not any(e['event']=='action_result' for e in c.snapshot()['events'])
        assert any(e['event']=='policy_denied' for e in c.snapshot()['events'])
    finally:sandbox.close()


import pytest
@pytest.mark.parametrize('raw',['{"action":"rollback_release","revision":1}', '{"action":"stop","action":"rollback_release"}', '{"action":"delete_database"}', '{"action":true}'])
def test_live_adapter_rejects_untrusted_control_fields(tmp_path, monkeypatch, raw):
    monkeypatch.setenv('GROQ_API_KEY', 'synthetic-key')
    monkeypatch.setenv('GROQ_MODEL', 'openai/gpt-oss-120b')
    s=Sandbox(tmp_path/'db','bad_release')
    try:
        model=GroqModel(httpx.MockTransport(lambda request: httpx.Response(200,json={'choices':[{'message':{'content':raw}}]})))
        c=Controller(s,model,tmp_path/'trace')
        assert asyncio.run(c.run())=='safe_stop'
        assert s.observe()['revision']==0
    finally:s.close()
