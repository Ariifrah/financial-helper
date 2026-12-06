def test_healthz(client):
    r = client.get("/healthz")
    assert r.status_code == 200 and r.json()["status"] == "ok" and r.json()["chunks"] > 0


def test_index_served(client):
    assert "FinLit Helper" in client.get("/").text


def test_chat_related(client):
    r = client.post("/api/chat", json={"question": "What is dollar cost averaging?"})
    assert r.status_code == 200 and r.json()["citations"]


def test_chat_refuses_advice(client):
    r = client.post("/api/chat", json={"question": "Which stocks should I buy?"})
    assert r.json()["mode"] == "refused" and r.json()["citations"] == []


def test_chat_validation(client):
    assert client.post("/api/chat", json={"question": "hi"}).status_code == 422
    assert client.post("/api/chat", json={"question": "x" * 501}).status_code == 422


def test_chat_caches_llm_answers(llm_client, fake_llm):
    q = {"question": "What is dollar cost averaging?"}
    llm_client.post("/api/chat", json=q)
    second = llm_client.post("/api/chat", json=q).json()
    assert second.get("cached") is True and len(fake_llm.calls) == 1


def test_chat_rate_limit():
    from fastapi.testclient import TestClient
    from app.config import Settings
    from app.main import create_app
    c = TestClient(create_app(Settings(rate_limit_per_min=2)))
    codes = [c.post("/api/chat", json={"question": "What is investing?"}).status_code for _ in range(4)]
    assert codes[:2] == [200, 200] and codes[-1] == 429


def test_simulate_ok_with_template_explanation(client):
    body = {"initial": 1000, "monthly": 200, "years": 10, "allocation": {"stocks": 60, "bonds": 40}, "n_paths": 300}
    r = client.post("/api/simulate", json=body).json()
    assert r["explanation_source"] == "template" and "$" in r["explanation"]
    assert r["final"]["nominal"]["p10"] <= r["final"]["nominal"]["p90"]


def test_simulate_uses_llm_when_available(llm_client):
    body = {"initial": 0, "monthly": 100, "years": 5, "allocation": {"cash": 100}, "n_paths": 200}
    assert llm_client.post("/api/simulate", json=body).json()["explanation_source"] == "llm"


def test_simulate_rejects_bad_allocation(client):
    body = {"initial": 0, "monthly": 100, "years": 5, "allocation": {"stocks": 70}}
    assert client.post("/api/simulate", json=body).status_code == 422
    body["allocation"] = {"stocks": 100, "unicorns": 0}
    assert client.post("/api/simulate", json=body).status_code == 422


def test_simulate_rejects_out_of_range(client):
    body = {"initial": 0, "monthly": 100, "years": 500, "allocation": {"stocks": 100}}
    assert client.post("/api/simulate", json=body).status_code == 422


def test_assumptions_endpoint(client):
    a = client.get("/api/assumptions").json()
    assert len(a["assets"]) == 6 and "disclaimer" in a
