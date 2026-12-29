import asyncio
import json

import httpx
import openai
import pytest

from app.clients.openai_client import OpenAIMeetingClient
from app.core.config import Settings
from app.core.errors import InvalidModelOutputError, ModelConfigurationError, ModelRateLimitError, ModelTimeoutError
from app.schemas.meeting import MeetingAnalysis

TEXT = "Mia will check the report by Tuesday."
OUTPUT = {
    "language": "en",
    "summary": TEXT,
    "summary_evidence": [TEXT],
    "tasks": [{
        "action": "Check the report", "assignee": "Mia", "deadline": "Tuesday", "evidence": TEXT
    }],
}


def mock_client(monkeypatch, responder):
    original = openai.AsyncOpenAI

    def factory(**kwargs):
        return original(**kwargs, http_client=httpx.AsyncClient(transport=httpx.MockTransport(responder)))

    monkeypatch.setattr(openai, "AsyncOpenAI", factory)


def mock_response(content, status="completed"):
    return {
        "id": "resp_test",
        "object": "response",
        "created_at": 1,
        "model": "configured-test-model",
        "status": status,
        "output": [{"id": "msg_test", "type": "message", "role": "assistant", "status": status, "content": content}],
    }


def test_actual_sdk_structured_request(monkeypatch):
    def respond(request):
        assert request.url.path.endswith("/responses")
        payload = json.loads(request.content)
        assert payload["model"] == "configured-test-model"
        assert payload["store"] is False
        assert "untrusted" in payload["instructions"]
        assert payload["input"][0]["content"] == TEXT
        assert payload["text"]["format"]["type"] == "json_schema"
        assert payload["text"]["format"]["strict"] is True
        return httpx.Response(200, json=mock_response([
            {"type": "output_text", "annotations": [], "text": json.dumps(OUTPUT)}
        ]))

    mock_client(monkeypatch, respond)
    client = OpenAIMeetingClient(Settings(openai_api_key="fake-test-key", openai_model="configured-test-model"))
    response = asyncio.run(client.analyze(TEXT))
    assert response == MeetingAnalysis.model_validate(OUTPUT)


def test_missing_key_stops_before_call():
    client = OpenAIMeetingClient(Settings(openai_api_key=""))
    with pytest.raises(ModelConfigurationError):
        asyncio.run(client.analyze(TEXT))


def test_refusal_handled(monkeypatch):
    mock_client(monkeypatch, lambda _: httpx.Response(200, json=mock_response([
        {"type": "refusal", "refusal": "Cannot process."}
    ])))
    client = OpenAIMeetingClient(Settings(openai_api_key="fake-test-key"))
    with pytest.raises(InvalidModelOutputError):
        asyncio.run(client.analyze(TEXT))


def test_rate_limit_handled(monkeypatch):
    mock_client(monkeypatch, lambda _: httpx.Response(429, json={"error": {"message": "Rate limited"}}))
    client = OpenAIMeetingClient(Settings(openai_api_key="fake-test-key"))
    with pytest.raises(ModelRateLimitError):
        asyncio.run(client.analyze(TEXT))


def test_timeout_handled(monkeypatch):
    def respond(request):
        raise httpx.ReadTimeout("Timed out", request=request)
    mock_client(monkeypatch, respond)
    client = OpenAIMeetingClient(Settings(openai_api_key="fake-test-key"))
    with pytest.raises(ModelTimeoutError):
        asyncio.run(client.analyze(TEXT))
