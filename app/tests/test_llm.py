"""Ollama backend tests. A fake transport stands in for Ollama: no network."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app import llm, main
from app.rag import Hit

CONTEXT = [Hit("library.md", "Undergraduates can borrow up to four books.", 0.4)]
REPLY = {
    "response": " Up to four books. ",
    "prompt_eval_count": 120,
    "eval_count": 30,
    "eval_duration": 1_500_000_000,  # 1.5 s in nanoseconds
}


def fake_ollama(status=200, body=None, seen=None):
    def handler(request):
        if seen is not None:
            seen.append(request)
        if isinstance(body, Exception):
            raise body
        return httpx.Response(status, json=REPLY if body is None else body)

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_reads_answer_and_token_numbers(monkeypatch):
    monkeypatch.setenv("OLLAMA_URL", "http://ollama-test:11434/")
    monkeypatch.setenv("OLLAMA_MODEL", "qwen2.5:0.5b")
    seen = []
    result = llm.ollama_generate(
        "How many books?", CONTEXT, client=fake_ollama(seen=seen)
    )
    assert result.answer == "Up to four books."
    assert result.prompt_tokens == 120
    assert result.completion_tokens == 30
    assert result.tokens_per_second == pytest.approx(20.0)  # 30 tokens / 1.5 s

    request = seen[0]
    assert str(request.url) == "http://ollama-test:11434/api/generate"
    payload = json.loads(request.content)
    assert payload["model"] == "qwen2.5:0.5b"
    assert payload["stream"] is False
    assert "borrow up to four books" in payload["prompt"]
    assert "How many books?" in payload["prompt"]


@pytest.mark.parametrize(
    "client",
    [
        fake_ollama(status=404, body={"error": "model not found"}),
        fake_ollama(status=500, body={"error": "out of memory"}),
        fake_ollama(body=httpx.ConnectError("refused")),
        fake_ollama(body=httpx.ReadTimeout("too slow")),
        fake_ollama(body={"no_response_key": True}),
        fake_ollama(body={"response": "   "}),
    ],
    ids=[
        "model-missing",
        "server-error",
        "not-running",
        "timeout",
        "bad-reply",
        "empty",
    ],
)
def test_every_failure_becomes_llm_error(client):
    with pytest.raises(llm.LLMError):
        llm.ollama_generate("How many books?", CONTEXT, client=client)


def test_prompt_says_when_no_docs_matched():
    assert "(no matching documents)" in llm.build_prompt("Hello?", [])


# ---------- Through the API ----------

client = TestClient(main.app)


def test_ask_uses_ollama_and_records_metrics(monkeypatch):
    monkeypatch.setenv("LLM_BACKEND", "ollama")
    result = llm.LLMResult("Up to four books.", "qwen2.5:0.5b", 120, 30, 20.0)
    monkeypatch.setattr(llm, "ollama_generate", lambda question, context: result)

    data = client.post("/ask", json={"question": "How many books can I borrow?"}).json()
    assert data["answer"] == "Up to four books."
    assert data["backend"] == "ollama"
    assert data["fallback"] is False
    assert data["sources"][0] == "library.md"

    body = client.get("/metrics").text
    assert (
        'secureserve_llm_tokens_total{model="qwen2.5:0.5b",type="completion"}' in body
    )
    assert 'secureserve_llm_tokens_per_second_count{model="qwen2.5:0.5b"}' in body
    assert 'secureserve_llm_latency_seconds_count{model="qwen2.5:0.5b"}' in body
    assert 'secureserve_answers_total{backend="ollama"}' in body


def test_ask_falls_back_to_mock_when_ollama_fails(monkeypatch):
    monkeypatch.setenv("LLM_BACKEND", "ollama")
    monkeypatch.setenv("OLLAMA_MODEL", "qwen2.5:0.5b")

    def broken(question, context):
        raise llm.LLMError("ConnectError: refused")

    monkeypatch.setattr(llm, "ollama_generate", broken)
    response = client.post("/ask", json={"question": "How many books can I borrow?"})
    assert response.status_code == 200
    data = response.json()
    assert data["backend"] == "mock"
    assert data["fallback"] is True
    assert data["answer"].startswith(main.MOCK_ANSWER)
    assert (
        'secureserve_llm_errors_total{model="qwen2.5:0.5b"}'
        in client.get("/metrics").text
    )


def test_health_reports_ollama_backend(monkeypatch):
    monkeypatch.setenv("LLM_BACKEND", "ollama")
    assert client.get("/health").json()["backend"] == "ollama"


def test_ollama_is_not_asked_when_no_document_matches(monkeypatch):
    monkeypatch.setenv("LLM_BACKEND", "ollama")

    def must_not_run(question, context):
        raise AssertionError("Ollama was called without any context")

    monkeypatch.setattr(llm, "ollama_generate", must_not_run)
    data = client.post("/ask", json={"question": "zzzz qqqq"}).json()
    assert data["answer"] == llm.NOT_FOUND
    assert data["backend"] == "ollama"
    assert data["fallback"] is False
    assert data["sources"] == []


def test_prompt_tells_the_model_what_to_say_when_unsure():
    assert llm.NOT_FOUND in llm.SYSTEM_PROMPT
    assert "not allowed" in llm.SYSTEM_PROMPT
