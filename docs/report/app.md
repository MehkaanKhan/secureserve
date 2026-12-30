# App and AI (Member A: Muhammad Baidar Bakht)

## What I built
The service the whole pipeline deploys: a FastAPI app in `app/` that answers questions about
university documents. It has three endpoints: `/health` for the Docker and Kubernetes probes,
`/ask` for questions and `/metrics` for Prometheus. A question goes through two steps.
Retrieval (RAG) finds the three most relevant passages in the sample documents, stored in
ChromaDB. A backend then writes the answer: `mock` by default, or `ollama` with the
`qwen2.5:0.5b` model.

Work was split into three issues, each one pull request reviewed by another member: #1/#2
(FastAPI, mock backend, metrics, tests), #7 (RAG with ChromaDB) and #11 (Ollama backend and
LLM metrics).

## Design decisions
- **Mock backend first.** The plan's fallback rule is "the pipeline is the project". The mock
  answer needs no model, so CI, Docker, Kubernetes, ArgoCD and monitoring could all be built
  and tested before any model was running, and the demo still works if Ollama is unstable.
- **Our own embedding.** Chroma's default embedding downloads an ML model at Pod start-up. We
  hash words and word pairs into a 4096-dimensional unit vector instead: no download, the same
  vector on every Pod, and simple enough to explain. It matches words, not meaning, which is
  enough for a few short documents.
- **Idempotent ingest.** Both API Pods load the documents on start. Upsert with fixed chunk ids
  means two Pods starting together never create duplicates.
- **Fail soft, but visibly.** If Chroma is down, retrieval uses an in-memory copy and `/health`
  shows `"rag": "memory"`. If Ollama fails, `/ask` returns the mock answer with
  `"fallback": true` and `secureserve_llm_errors_total` goes up. Users always get an answer;
  operators see the failure in Grafana.
- **Bounded metrics.** Labels use the route template, never the raw URL, so a scan of random
  paths cannot create unlimited time series in Prometheus.

## LLM metrics
Ollama's reply includes `eval_count` (tokens written) and `eval_duration` (nanoseconds), so
tokens per second is `eval_count / (eval_duration / 1e9)`. The app exports latency, prompt and
completion tokens, tokens per second and errors per model, which Grafana shows during the k6
load test.

## Real model results (laptop CPU, no GPU)
Tested with Ollama 0.40 and `qwen2.5:0.5b` (397 MB) on a laptop CPU: about 26 tokens per second
and 5 seconds per answer on average, most of it spent reading the roughly 400-token prompt.
Retrieval picked the right document for every question. The first prompt let the model
contradict the documents (it said phones are allowed in exams and the library opens on
Sundays) and answer questions outside them ("Paris" for the capital of France). A stricter
prompt fixed the contradictions, and the app no longer calls the model when no document
matches. With these, out of 8 questions: 4 correct, 1 correctly refused, 2 refused although the
passage was there, and 1 partly wrong. A 0.5B model trades accuracy for speed; refusing is
safer than a wrong answer.

## Testing
32 pytest tests run in CI on every pull request, with no network: endpoints and validation,
chunking and embedding, each sample question finding the right document, fallback to memory
when Chroma is down, Ollama replies through a fake transport (30 tokens in 1.5 s gives exactly
20 tokens/s), six Ollama failure cases, and the metrics. Retrieval was also tested by hand
against a real ChromaDB 1.5.9 server: every sample question found the right document, and a
second ingest still left 7 chunks.

## Limitations
- The embedding matches shared words; a question using different words than the documents
  (synonyms) may retrieve the wrong passage.
- `qwen2.5:0.5b` is very small: it sometimes refuses when the answer is in the passage, and can
  still get details wrong. A larger model would be more accurate but slower on a CPU.
- Kubernetes has no Ollama Deployment yet, so in the cluster the app runs in mock mode.

## AI use
Claude Code helped write the retrieval and Ollama code, the sample documents and the tests, and
drafted this section. I reviewed, ran and tested every change, and each pull request says so in
its description.
