import asyncio
import hashlib
import json

import httpx
import pytest

from src.sentinel import GroqModel, Controller, Sandbox
from src.usage import UsageBudget, BudgetExceeded
from tools.audit_replay import reconstruct, replay_compound
from tools.compound_recovery import CASES, RulePolicy, run_one


def test_usage_budget_blocks_before_transport(monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY', 'synthetic-test-key')
    monkeypatch.setenv('GROQ_MODEL', 'openai/gpt-oss-120b')
    requests=[]
    def handler(request):
        requests.append(request)
        assert json.loads(request.content)['max_completion_tokens']==1024
        return httpx.Response(200,json={'choices':[{'message':{'content':'{"action":"stop"}'}}],
                                       'usage':{'prompt_tokens':100,'completion_tokens':20}})
    model=GroqModel(httpx.MockTransport(handler),budget=UsageBudget(max_calls=1))
    async def go():
        await model.decide({'revision':0},'')
        with pytest.raises(BudgetExceeded):
            await model.decide({'revision':0},'')
    asyncio.run(go())
    assert len(requests)==1
    u=model.budget.snapshot()
    assert u['attempts']==u['usage_reports']==1
    assert u['usage_unknown']==0
    assert u['prompt_tokens_reported']==100 and u['completion_tokens_reported']==20
    assert u['estimate_usd_reported_usage']==pytest.approx(0.000027)


def test_payload_budget_and_missing_usage(monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY','synthetic-test-key')
    monkeypatch.setenv('GROQ_MODEL','openai/gpt-oss-120b')
    requests=[]
    def handler(request):
        requests.append(request)
        return httpx.Response(200,json={'choices':[{'message':{'content':'{"action":"stop"}'}}]})
    small=GroqModel(httpx.MockTransport(handler),budget=UsageBudget(max_request_bytes=128))
    with pytest.raises(BudgetExceeded):
        asyncio.run(small.decide({'revision':0},''))
    assert requests==[] and small.budget.attempts==0
    model=GroqModel(httpx.MockTransport(handler))
    asyncio.run(model.decide({'revision':0},''))
    u=model.budget.snapshot()
    assert u['usage_unknown']==1 and u['usage_reports']==0
    assert u['estimate_usd_reported_usage'] is None


def test_cancelled_usage_not_refunded(monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY','synthetic-test-key')
    monkeypatch.setenv('GROQ_MODEL','openai/gpt-oss-120b')
    async def run():
        entered=asyncio.Event()
        async def handler(request):
            entered.set()
            await asyncio.sleep(30)
        model=GroqModel(httpx.MockTransport(handler),budget=UsageBudget(max_calls=1))
        task=asyncio.create_task(model.decide({'revision':0},''))
        await asyncio.wait_for(entered.wait(),2)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        u=model.budget.snapshot()
        assert u['attempts']==1 and u['usage_unknown']==1 and not model.budget.pending
        with pytest.raises(BudgetExceeded):
            await model.decide({'revision':0},'')
    asyncio.run(run())


def test_controller_budget_stop_no_effect(tmp_path,monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY','synthetic-test-key')
    monkeypatch.setenv('GROQ_MODEL','openai/gpt-oss-120b')
    calls=[]
    def handler(request):
        calls.append(1)
        return httpx.Response(200,json={'choices':[{'message':{'content':'{"action":"restart"}'}}],
                                       'usage':{'prompt_tokens':50,'completion_tokens':10}})
    s=Sandbox(tmp_path/'db','bad_release')
    try:
        model=GroqModel(httpx.MockTransport(handler),budget=UsageBudget(max_calls=1))
        c=Controller(s,model,tmp_path/'trace.jsonl')
        assert asyncio.run(c.run())=='safe_stop'
        assert len(calls)==1 and s.observe()['revision']==0
        assert all(not e['changed'] for e in c.snapshot()['events'] if e['event']=='action_result')
        usage=[e for e in c.snapshot()['events'] if e['event']=='provider_usage']
        assert usage[-1]['attempts']==1
    finally:s.close()


def test_reconstruct_and_execute_replay(tmp_path):
    trace=tmp_path/'original.jsonl'
    assert asyncio.run(run_one(CASES[0],RulePolicy(),trace))['pass']
    digest=hashlib.sha256(trace.read_bytes()).hexdigest()
    receipt=reconstruct(trace,digest)
    assert receipt['status']=='verified_recovery'
    assert len(receipt['actions'])==2 and receipt['external_hash_verified']
    outcome=asyncio.run(replay_compound(receipt,CASES[0][0],tmp_path/'replay.jsonl'))
    assert outcome['pass'],outcome
    rows=[json.loads(x) for x in trace.read_bytes().splitlines()]
    effect=next(e for e in rows if e['event']=='action_result')
    effect['revision']+=1
    altered=tmp_path/'altered.jsonl'
    altered.write_text('\n'.join(json.dumps(x) for x in rows)+'\n')
    with pytest.raises(ValueError,match='hash'):
        reconstruct(altered,digest)
    with pytest.raises(ValueError,match='revision'):
        reconstruct(altered)
    altered.write_text('\n'.join(json.dumps(x) for x in rows[:-1])+'\n')
    with pytest.raises(ValueError,match='boundary'):
        reconstruct(altered)


def test_process_stop_after_admitted_effect(tmp_path):
    from src.process_sandbox import ProcessSandbox
    from src.sentinel import FixtureModel
    s=ProcessSandbox(tmp_path/'runtime','bad_release')
    try:
        before=s.observe()
        def sink(event):
            if event['event']=='action_result':
                c.kill()
        c=Controller(s,FixtureModel(),tmp_path/'after-effect.jsonl',
                     submit=s.submit,health=s.health,event_sink=sink)
        assert asyncio.run(c.run())=='killed'
        after=s.observe()
        assert after['revision']==before['revision']+1
        assert after['release']=='v1' and after['worker_pid']!=before['worker_pid']
        assert s.existing_orders()==(('existing-order',4200,'accepted'),)
        r=reconstruct(tmp_path/'after-effect.jsonl')
        assert len(r['actions'])==1 and r['status']=='killed'
    finally: s.close()
