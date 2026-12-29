import asyncio
import json

import httpx
import openai
import pytest
from pydantic import ValidationError

from app.clients.factory import create_meeting_model
from app.clients.gemini_client import GeminiMeetingClient
from app.clients.openai_client import OpenAIMeetingClient
from app.core.config import Settings
from app.core.errors import (
    InvalidModelOutputError, ModelConfigurationError,
    ModelRateLimitError, ModelTimeoutError, ModelUnavailableError,
)
from app.schemas.meeting import MeetingAnalysis

TEXT = "Mia will check the report by Tuesday."
OUTPUT = {
    "language": "en", "summary": TEXT, "summary_evidence": [TEXT],
    "tasks": [{"action": "Check the report", "assignee": "Mia",
               "deadline": "Tuesday", "evidence": TEXT}],
}


def mock_client(monkeypatch, responder):
    original = openai.AsyncOpenAI

    def factory(**kwargs):
        return original(**kwargs, http_client=httpx.AsyncClient(transport=httpx.MockTransport(responder)))

    monkeypatch.setattr(openai, "AsyncOpenAI", factory)


def completion(content, finish_reason="stop"):
    return {
        "id": "gemini_test", "object": "chat.completion", "created": 1,
        "model": "configured-gemini-model",
        "choices": [{"index": 0, "finish_reason": finish_reason,
                     "message": {"role": "assistant", "content": content}}],
    }


def client():
    return GeminiMeetingClient(Settings(
        ai_provider="gemini", gemini_api_key="fake-gemini-test-key",
        gemini_model="configured-gemini-model",
    ))


def test_provider_selection():
    assert isinstance(create_meeting_model(Settings(ai_provider="gemini")), GeminiMeetingClient)
    assert isinstance(create_meeting_model(Settings(ai_provider="openai")), OpenAIMeetingClient)
    with pytest.raises(ValidationError):
        Settings(ai_provider="unknown")


def test_actual_sdk_gemini_structured_request(monkeypatch):
    def respond(request):
        assert request.url.host == "generativelanguage.googleapis.com"
        assert request.url.path == "/v1beta/openai/chat/completions"
        assert request.headers["authorization"] == "Bearer fake-gemini-test-key"
        body = json.loads(request.content)
        assert body["model"] == "configured-gemini-model"
        assert body["messages"][0]["role"] == "system"
        assert "untrusted" in body["messages"][0]["content"]
        assert body["messages"][1] == {"role": "user", "content": TEXT}
        assert body["response_format"]["type"] == "json_schema"
        return httpx.Response(200, json=completion(json.dumps(OUTPUT)))
    mock_client(monkeypatch, respond)
    assert asyncio.run(client().analyze(TEXT)) == MeetingAnalysis.model_validate(OUTPUT)


@pytest.mark.parametrize("key", ["", "your_gemini_api_key"])
def test_missing_key(key):
    with pytest.raises(ModelConfigurationError):
        asyncio.run(GeminiMeetingClient(Settings(gemini_api_key=key)).analyze(TEXT))


@pytest.mark.parametrize("status,exception", [(401, ModelConfigurationError), (429, ModelRateLimitError), (500, ModelUnavailableError)])
def test_http_errors(monkeypatch, status, exception):
    mock_client(monkeypatch, lambda _: httpx.Response(status, json={"error": {"message": "test error"}}))
    with pytest.raises(exception):
        asyncio.run(client().analyze(TEXT))


def test_timeout(monkeypatch):
    def respond(request):
        raise httpx.ReadTimeout("Timed out", request=request)
    mock_client(monkeypatch, respond)
    with pytest.raises(ModelTimeoutError):
        asyncio.run(client().analyze(TEXT))


@pytest.mark.parametrize("content,reason", [
    ("invalid JSON", "stop"), (json.dumps(OUTPUT), "length"),
    (json.dumps(OUTPUT), "content_filter"),
])
def test_invalid_output(monkeypatch, content, reason):
    mock_client(monkeypatch, lambda _: httpx.Response(200, json=completion(content, reason)))
    with pytest.raises(InvalidModelOutputError):
        asyncio.run(client().analyze(TEXT))
