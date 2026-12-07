import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.llm import LLMClient, LLMError
from app.main import create_app


def model_client():
    return LLMClient("test-key", "https://example.invalid/v1", "test-model")


@pytest.mark.parametrize("payload", [
    None, [], {}, {"choices": None}, {"choices": []},
    {"choices": [None]}, {"choices": [{"message": None}]},
    *({"choices": [{"message": {"content": value}}]}
      for value in (None, [], {}, 123, "", "   ")),
])
def test_invalid_model_content_is_a_recoverable_error(monkeypatch, payload):
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: httpx.Response(200, json=payload))
    with pytest.raises(LLMError):
        model_client().chat("system", "question")


def test_valid_response_is_trimmed(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: httpx.Response(
        200, json={"choices": [{"message": {"content": " Answer [1]. \n"}}]}))
    assert model_client().chat("system", "question") == "Answer [1]."


def test_invalid_model_response_falls_back_for_both_endpoints(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: httpx.Response(
        200, json={"choices": [{"message": {"content": None}}]}))
    with TestClient(create_app(Settings(llm_api_key=""), llm=model_client())) as client:
        chat = client.post("/api/chat", json={"question": "What is dollar cost averaging?"})
        assert chat.status_code == 200
        assert chat.json()["mode"] == "extractive"
        assert chat.json()["citations"] and chat.json()["note"]
        simulation = client.post("/api/simulate", json={
            "initial": 1000, "monthly": 100, "years": 1,
            "allocation": {"cash": 100}, "n_paths": 200,
        })
        assert simulation.status_code == 200
        assert simulation.json()["explanation_source"] == "template"
        assert simulation.json()["explanation"]
