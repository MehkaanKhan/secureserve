"""Ollama backend: send the question and the RAG context to a local model.

Ollama's /api/generate replies with the answer plus timing numbers, which
become the LLM metrics in app/main.py:
    prompt_eval_count   tokens in the prompt
    eval_count          tokens the model wrote
    eval_duration       time spent writing them, in nanoseconds
So tokens per second = eval_count / (eval_duration / 1e9).
"""

import os
from dataclasses import dataclass

import httpx

from app.rag import Hit

# Tested against qwen2.5:0.5b on sample questions: the looser first version said phones are
# allowed in exams and the library opens on Sundays, both the opposite of the documents.
NOT_FOUND = "I could not find that in the documents."
SYSTEM_PROMPT = (
    "You answer questions about university documents. Answer ONLY from the context. "
    "If the context says something is not allowed, say it is not allowed. "
    f"If the answer is not in the context, say: {NOT_FOUND} "
    "Answer in one or two sentences."
)


class LLMError(Exception):
    """Ollama could not answer: not running, model missing, timeout, bad reply."""


@dataclass
class LLMResult:
    answer: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    tokens_per_second: float


def settings() -> tuple[str, str, float]:
    url = os.getenv("OLLAMA_URL", "http://ollama:11434").rstrip("/")
    model = os.getenv("OLLAMA_MODEL", "qwen2.5:0.5b")
    timeout = float(os.getenv("OLLAMA_TIMEOUT", "60"))
    return url, model, timeout


def build_prompt(question: str, context: list[Hit]) -> str:
    passages = "\n\n".join(f"[{hit.source}]\n{hit.text}" for hit in context)
    return f"Context:\n{passages or '(no matching documents)'}\n\nQuestion: {question}"


def ollama_generate(question: str, context: list[Hit], client=httpx) -> LLMResult:
    url, model, timeout = settings()
    payload = {
        "model": model,
        "system": SYSTEM_PROMPT,
        "prompt": build_prompt(question, context),
        "stream": False,
        # Low temperature: stick to the context. num_predict caps the answer
        # length, so one request cannot keep the model busy for minutes.
        "options": {"temperature": 0.2, "num_predict": 200},
    }
    try:
        response = client.post(f"{url}/api/generate", json=payload, timeout=timeout)
        response.raise_for_status()
        data = response.json()
        answer = data["response"].strip()
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        raise LLMError(f"{type(exc).__name__}: {exc}") from exc
    if not answer:
        raise LLMError("empty answer")

    completion = int(data.get("eval_count", 0))
    seconds = int(data.get("eval_duration", 0)) / 1e9
    return LLMResult(
        answer=answer,
        model=model,
        prompt_tokens=int(data.get("prompt_eval_count", 0)),
        completion_tokens=completion,
        tokens_per_second=completion / seconds if seconds else 0.0,
    )
