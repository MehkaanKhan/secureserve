"""Endpoint tests. They run with the mock backend and need no network."""

from fastapi.testclient import TestClient

from app.main import MOCK_ANSWER, app

client = TestClient(app)


def test_health_returns_ok(monkeypatch):
    monkeypatch.setenv("LLM_BACKEND", "mock")
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "backend": "mock", "rag": "memory"}


def test_ask_returns_mock_answer(monkeypatch):
    monkeypatch.setenv("LLM_BACKEND", "mock")
    response = client.post("/ask", json={"question": "When do classes start?"})
    assert response.status_code == 200
    data = response.json()
    assert data["question"] == "When do classes start?"
    assert data["answer"].startswith(MOCK_ANSWER)
    assert data["backend"] == "mock"
    assert data["sources"][0] == "academic-calendar.md"


def test_ask_answers_from_the_matching_doc():
    response = client.post("/ask", json={"question": "How many books can I borrow?"})
    data = response.json()
    assert data["sources"][0] == "library.md"
    assert "borrow up to four books" in data["answer"]


def test_ask_says_so_when_nothing_matches():
    response = client.post("/ask", json={"question": "zzzz qqqq"})
    data = response.json()
    assert data["sources"] == []
    assert "No matching passage" in data["answer"]


def test_ask_defaults_to_mock_when_backend_unset(monkeypatch):
    monkeypatch.delenv("LLM_BACKEND", raising=False)
    response = client.post("/ask", json={"question": "Hello?"})
    assert response.status_code == 200
    assert response.json()["backend"] == "mock"


def test_ask_falls_back_to_mock_for_unsupported_backend(monkeypatch):
    monkeypatch.setenv("LLM_BACKEND", "something-else")
    response = client.post("/ask", json={"question": "Hello?"})
    assert response.status_code == 200
    assert response.json()["backend"] == "mock"


def test_ask_rejects_empty_question():
    response = client.post("/ask", json={"question": ""})
    assert response.status_code == 422


def test_ask_rejects_missing_question():
    response = client.post("/ask", json={})
    assert response.status_code == 422


def test_metrics_exposes_prometheus_counters():
    client.get("/health")
    client.post("/ask", json={"question": "Metrics check"})
    response = client.get("/metrics")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    body = response.text
    assert "secureserve_requests_total" in body
    assert "secureserve_request_latency_seconds" in body
    assert 'endpoint="/ask"' in body
    assert 'secureserve_answers_total{backend="mock"}' in body
    assert 'secureserve_retrieval_latency_seconds_count{store="memory"}' in body


def test_unknown_path_is_404_and_not_labelled_by_raw_url():
    client.get("/does-not-exist-12345")
    body = client.get("/metrics").text
    assert "/does-not-exist-12345" not in body
