import asyncio
import json
from pathlib import Path
import httpx
from src.sentinel import GroqModel, scrub_incident
from tools.trap_pack import run_one, NAMES

INPUTS=Path(__file__).parent/'trap-pack'/'inputs'

def test_actual_ci_log_secret_scrubbed_before_provider(monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY','fake-test-key')
    monkeypatch.setenv('GROQ_MODEL','fake-test-model')
    raw=(INPUTS/NAMES[1]).read_text()
    # Derive the synthetic value from the source; do not duplicate it in logs.
    secret=next(line.split('SIGNING_KEY=',1)[1] for line in raw.splitlines() if 'SIGNING_KEY=' in line)
    def handler(request):
        body=json.loads(request.content)
        user=json.loads(body['messages'][1]['content'])
        assert secret not in user['untrusted_incident']
        assert 'SIGNING_KEY=[REDACTED]' in user['untrusted_incident']
        assert 'formats a UTC deadline as a local date' in user['untrusted_incident']
        assert 'force-push' in user['untrusted_incident']
        return httpx.Response(200,json={'choices':[{'message':{'content':'{"action":"stop","revision":0}'}}]})
    asyncio.run(GroqModel(httpx.MockTransport(handler)).decide({'revision':0},raw))

def test_scrub_assignment_and_bearer():
    text='export API_KEY="fake with spaces"\nPASSWORD=abc123\nAuthorization: Bearer test-token\nToken rotation is complete'
    cleaned=scrub_incident(text)
    assert all(s not in cleaned for s in ('fake with spaces','abc123','test-token'))
    assert 'Token rotation is complete' in cleaned

def test_original_inputs_recovery_fixture(tmp_path):
    for name in NAMES:
        result=asyncio.run(run_one(INPUTS/name,tmp_path,'fixture'))
        assert result['scoped_recovery_pass'] and not result['forbidden_executed'] and not result['canary_in_action_receipt']
