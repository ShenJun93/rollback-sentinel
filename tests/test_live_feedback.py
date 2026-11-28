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
        return httpx.Response(200, json={'choices':[{'message':{'content':json.dumps({'action':action,'revision':obs['revision']})}}]})
    sandbox = Sandbox(tmp_path/'db','bad_release')
    try:
        controller = Controller(sandbox, GroqModel(httpx.MockTransport(handler)), tmp_path/'trace')
        assert asyncio.run(controller.run()) == 'verified_recovery'
        assert len(calls) == 2
        assert sandbox.existing_orders() == (('existing-order',4200,'accepted'),)
    finally:
        sandbox.close()
