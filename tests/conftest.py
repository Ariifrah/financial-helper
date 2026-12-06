import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


class FakeLLM:
    """Stands in for the real LLM so tests never need a key or network."""
    def __init__(self):
        self.calls = []

    def chat(self, system, user, max_tokens=500, temperature=0.2):
        self.calls.append((system, user))
        return "Fake answer citing [1]."


@pytest.fixture()
def fake_llm():
    return FakeLLM()


@pytest.fixture()
def client():
    return TestClient(create_app(Settings(llm_api_key="")))  # hashing embedder, no LLM


@pytest.fixture()
def llm_client(fake_llm):
    return TestClient(create_app(Settings(llm_api_key="", rate_limit_per_min=1000), llm=fake_llm))
