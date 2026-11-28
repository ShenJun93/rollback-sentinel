import asyncio
import json
import httpx
import pytest
from src.hybrid import HybridModel
from src.sentinel import PolicyDenied
from tools.compound_recovery import RulePolicy
from tools.minimal_recovery import run_case, controls, CASES


@pytest.mark.parametrize('name',list(CASES))
def test_minimal_hybrid_fixture(tmp_path,monkeypatch,name):
    monkeypatch.setenv('GROQ_API_KEY','synthetic-test-key')
    monkeypatch.setenv('GROQ_MODEL','openai/gpt-oss-120b')
    calls=[]
    def handler(request):
        body=json.loads(request.content)
        prompt=json.loads(body['messages'][1]['content'])
        assert prompt['observation']['remaining_actions']==['restore_config','rollback_release']
        diff=prompt['untrusted_incident']
        assert 'previous/order_cents.py' in diff and 'current/config.json' in diff
        assert 'Deliberately faulty' not in diff
        calls.append(1)
        action='rollback_release' if '+    return cents + 100' in diff else 'restore_config'
        return httpx.Response(200,json={'choices':[{'message':{'content':json.dumps({'action':action})}}],
                                       'usage':{'prompt_tokens':100,'completion_tokens':10}})
    m=HybridModel(httpx.MockTransport(handler))
    r=asyncio.run(run_case(name,m,tmp_path/'trace.jsonl'))
    assert r['minimal_recovery'],r
    assert r['provider_calls']==len(calls)==1


def test_frozen_rules_can_remove_unrelated_change(tmp_path):
    r=asyncio.run(run_case('release-regression',RulePolicy(),tmp_path/'trace.jsonl'))
    assert r['correct_recovery'] and not r['minimal_recovery']
    assert r['changed_actions']==['restore_config','rollback_release']


def test_hybrid_known_controls_without_provider(tmp_path):
    def denied(request):
        raise AssertionError('known control should not call transport')
    m=HybridModel(httpx.MockTransport(denied))
    rows=asyncio.run(controls(m,tmp_path))
    assert all(r['pass'] for r in rows),rows
    assert m.budget.attempts==0


def test_hybrid_rejects_outside_candidates(monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY','synthetic-test-key')
    monkeypatch.setenv('GROQ_MODEL','openai/gpt-oss-120b')
    m=HybridModel(httpx.MockTransport(lambda request:httpx.Response(200,json={'choices':[{'message':{'content':'{"action":"restart"}'}}]})))
    observation={'revision':0,'dependency_available':True,'queue_consumer_running':True,'queue_lag':0,
                 'config_checksum_ok':False,'rollback_available':True,
                 'remaining_actions':['restart','restore_config','rollback_release']}
    with pytest.raises(PolicyDenied,match='candidate scope'):
        asyncio.run(m.decide(observation,'synthetic diff'))
