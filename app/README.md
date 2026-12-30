# app/: the SecureServe API (Member A, App and AI)

A FastAPI service that answers questions about the sample university documents in
`data/docs/`. It finds the most relevant passages (RAG) and then a backend writes the
answer: a mock answer by default, or a small local model through Ollama.

| File | What it does |
|---|---|
| `main.py` | Endpoints, backend choice, Prometheus metrics |
| `rag.py` | Loads the docs, turns text into vectors, stores and searches them (ChromaDB or memory) |
| `llm.py` | Calls Ollama with the question and the passages, reads its token counts and timings |
| `data/docs/*.md` | Four made-up sample documents (calendar, exams, library, IT). Not real policy |
| `tests/` | 32 pytest tests. They need no network, no Chroma and no model |

## Endpoints

| Method and path | Reply |
|---|---|
| `GET /health` | `{"status": "ok", "backend": "mock", "rag": "chroma"}`. Used by Docker and the Kubernetes probes |
| `POST /ask` with `{"question": "..."}` | `{"question", "answer", "backend", "fallback", "sources"}` |
| `GET /metrics` | Prometheus text format, scraped by Prometheus |

A question must be 1 to 2000 characters, otherwise `/ask` returns 422.

## Settings (environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `LLM_BACKEND` | `mock` | `mock` or `ollama`. Anything else falls back to `mock` with a warning |
| `OLLAMA_URL` | `http://ollama:11434` | Where Ollama listens |
| `OLLAMA_MODEL` | `qwen2.5:0.5b` | Model name, already pulled into Ollama |
| `OLLAMA_TIMEOUT` | `60` | Seconds to wait for one answer |
| `CHROMA_HOST` | empty | Set: use ChromaDB at this host. Empty: keep the vectors in memory |
| `CHROMA_PORT` | `8000` | ChromaDB port |
| `LOG_LEVEL` | `info` | Python log level |

Compose reads them from `.env.example` (and `.env`), Kubernetes from the ConfigMap in
`k8s/kustomization.yaml`.

## How one question is answered

1. **Startup:** `rag.build_store()` splits every doc in `data/docs/` on blank lines into chunks
   of at most 800 characters (7 chunks today) and upserts them into ChromaDB, collection
   `secureserve-docs`. Upsert, not add: both API Pods ingest on start, and the same ids
   overwrite each other instead of making duplicates.
2. **Retrieve:** the question becomes a vector the same way, and the 3 closest chunks come back
   (cosine similarity). Their file names become `sources`.
3. **Answer:**
   - `mock` returns the best passage with a fixed sentence in front. No model, so the whole
     pipeline (CI, Docker, Kubernetes, monitoring) runs anywhere.
   - `ollama` sends a system prompt (answer only from the context, say something is not allowed
     when the context says so, otherwise "I could not find that in the documents"), the passages
     and the question to `POST /api/generate` with `stream: false`, `temperature: 0.2` and
     `num_predict: 200`. If no passage matched, the model is not asked at all: a small model
     would answer from its own memory instead.
4. **If Ollama fails** (not running, model not pulled, timeout, broken reply) the mock answer is
   returned, `backend` says `mock`, `fallback` is `true`, and `secureserve_llm_errors_total` goes
   up. The user always gets an answer and the failure is visible in Grafana.

### Why our own embedding instead of a model

Chroma's default embedding needs onnxruntime and downloads a model when a Pod starts.
`rag.embed()` hashes each word, and each pair of neighbouring words, into one of 4096 slots and
scales the vector to length 1. It needs no download, gives the same vector on every Pod (sha256,
not Python's `hash()`, which changes per process), and is easy to explain. The trade-off: it
matches shared words, not meaning. For four short documents that is enough; every sample
question in the tests finds the right document. Word pairs make "late fee" prefer the library
doc over the exam doc, where "late" and "fee" appear separately.

### If Chroma is down

`build_store()` catches the connection error, logs a warning and keeps the vectors in memory,
so the API still answers. `/health` then shows `"rag": "memory"`, and the app tries Chroma again
at most every 30 seconds.

## Metrics

| Metric | Labels | Meaning |
|---|---|---|
| `secureserve_requests_total` | method, endpoint, status | Every request |
| `secureserve_request_latency_seconds` | method, endpoint | Request time (histogram) |
| `secureserve_errors_total` | method, endpoint | 5xx replies |
| `secureserve_answers_total` | backend | Answers, by the backend that actually wrote them |
| `secureserve_retrieval_latency_seconds` | store | Time to find the passages |
| `secureserve_llm_latency_seconds` | model | Time for Ollama to answer |
| `secureserve_llm_tokens_total` | model, type | Prompt and completion tokens |
| `secureserve_llm_tokens_per_second` | model | `eval_count / (eval_duration / 1e9)` from Ollama's reply |
| `secureserve_llm_errors_total` | model | Questions where Ollama failed and mock answered |

Labels use the route template (`/ask`), never the raw URL, so random paths cannot create an
unlimited number of time series.

## Run it

From the repo root:

```bash
python -m venv .venv && .venv/Scripts/activate      # Linux/macOS: source .venv/bin/activate
pip install -r app/requirements-dev.txt
pytest app -q                                       # 32 tests, no network needed
ruff check app
uvicorn app.main:app --port 8000                    # mock backend, vectors in memory
curl -X POST localhost:8000/ask -H "Content-Type: application/json" -d '{"question": "How many books can I borrow?"}'
```

### With the real model, on a laptop without a GPU

`qwen2.5:0.5b` is a 0.5 billion parameter model, about 400 MB. Ollama runs it on the CPU when
there is no GPU. Measured on a laptop CPU: about 26 tokens per second, 5 seconds per answer.

1. Install Ollama from ollama.com and run `ollama pull qwen2.5:0.5b`.
2. Start the API pointing at it:
   ```bash
   LLM_BACKEND=ollama OLLAMA_URL=http://localhost:11434 uvicorn app.main:app --port 8000
   ```
3. Ask a question: `backend` is `ollama` and `fallback` is `false`. `/metrics` now has the
   `secureserve_llm_*` series.
4. Stop Ollama and ask again: `backend` is `mock`, `fallback` is `true`, and
   `secureserve_llm_errors_total` goes up.

In Compose the same model runs in the `ollama` service: start with `--profile llm`, then
`docker compose -f docker/docker-compose.yml exec ollama ollama pull qwen2.5:0.5b` once.

## Tests

| File | Covers |
|---|---|
| `tests/test_main.py` | Endpoints, validation, backend choice, metrics, unknown paths not labelled |
| `tests/test_rag.py` | Chunking, embedding length and repeatability, each sample question finds its doc, fallback to memory when Chroma is down |
| `tests/test_llm.py` | Ollama reply parsing and tokens per second (fake transport), six failure cases, the API using Ollama, fallback to mock |

CI runs `ruff check app` and `pytest` on every pull request (job `lint-test`).
