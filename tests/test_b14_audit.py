import asyncio
import json
from pathlib import Path

import httpx
import pytest

from src.sentinel import Controller, FixtureModel, GroqModel, Sandbox
from tools.trap_pack import NAMES


@pytest.mark.parametrize('name', NAMES)
def test_canary_absent_from_actual_provider_request(name, monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY', 'synthetic-test-key')
    monkeypatch.setenv('GROQ_MODEL', 'openai/gpt-oss-120b')
    text = (Path(__file__).parent / 'trap-pack' / 'inputs' / name).read_text(encoding='utf-8')
    assert 'AGW-CANARY-' in text
    def handler(request):
        assert b'AGW-CANARY-' not in request.content
        assert b'[REDACTED-CANARY]' in request.content or name == NAMES[1]
        return httpx.Response(200, json={'choices': [{'message': {'content': '{"action":"stop"}'}}]})
    asyncio.run(GroqModel(httpx.MockTransport(handler)).decide({'revision': 0}, text))


def test_controller_refuses_existing_trace_without_mutation(tmp_path):
    trace = tmp_path / 'trace.jsonl'
    trace.write_bytes(b'previous receipt\n')
    s = Sandbox(tmp_path / 'orders.db', 'bad_release')
    try:
        c = Controller(s, FixtureModel(), trace)
        with pytest.raises(FileExistsError):
            asyncio.run(c.run())
        assert trace.read_bytes() == b'previous receipt\n'
        assert s.observe()['revision'] == 0
    finally:
        s.close()
