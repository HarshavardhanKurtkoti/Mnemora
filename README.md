# Mnemora RAG System

Mnemora is an experimental, domain-specific Retrieval-Augmented Generation (RAG) system built with FastAPI, LangChain, Qdrant, and local Re-ranking models.

## Architecture Pipeline

```text
Ingest (PDF/MD/TXT/Web)
  ↓
Parse (Langchain Document Loaders)
  ↓
Chunk (Structure-aware + tiktoken-aware)
  ↓
Embed (OpenAI/HuggingFace)
  ↓
Store (Qdrant + BM25 Index)
  ↓
Query
  ↓
Vector + BM25 (Hybrid Retrieval)
  ↓
RRF (Reciprocal Rank Fusion)
  ↓
Cross Encoder (Re-ranking)
  ↓
LLM (Structured JSON Output via OpenAI/Local)
  ↓
Citation Validation (Backend-enforced chunk checks)
  ↓
Answer + Verified Sources
```

## Features
- **Strict Citation Validation:** Fabricated citations trigger an LLM retry; if persistent, the system safely falls back to "Insufficient evidence".
- **Token-Aware Chunking:** Uses `tiktoken` to respect OpenAI context window limitations instead of blunt character counting.
- **Deterministic Evaluation:** Provides Recall@K, HitRate@K, and MRR@K metrics for Vector, BM25, and Hybrid pipelines.
- **Evaluation:** The Evaluation tab is a historical CI snapshot with a link to its source. Generation is unmeasured when no judge key is provided. The simulated POST /api/v1/evaluation/run endpoint has been removed.

## Local checks

Use Python 3.11 or 3.12 in a virtual environment. Install with `pip install -r requirements.txt`, then run `python -m pytest -q`, `python eval/retrieval_eval.py` and `uvicorn src.main:app`. The first run downloads model weights. Local generation uses a mock without credentials. Run `python eval/ragas_eval.py` only with a configured OpenAI account if you accept provider charges. The default benchmark uses a fresh in-memory index and never modifies the application collection. Results go to `eval/results/*-latest.json`.

For the frontend use Node 24 and pnpm 10.25.0. In `frontend`, run `pnpm install --frozen-lockfile`, `pnpm quality`, `pnpm build` and `pnpm audit:bundle`. Set `NEXT_PUBLIC_REACT_SCAN=1` before `pnpm dev` to profile renders locally. Set `NEXT_PUBLIC_API_URL` to the API origin for hosted builds.

## Workspace access

The default local configuration is an unauthenticated development sandbox. Bind it to loopback and use test documents only. On Render or with `APP_ENV=production`, only `GET /health` is public. If no keys are configured, protected routes return 503. CORS preflight is handled separately.

1. Run `python scripts/workspace_key.py demo editor` in a private local terminal. Store the generated key in your password manager. Only the JSON object containing its digest goes on the server. Repeat with `demo viewer` for read access or another workspace slug for a separate dataset.
2. Set the API environment variable `WORKSPACE_KEYS` to a JSON array containing the generated objects. Use a stable name for each workspace. All keys with that name share its documents and query history. Replace or remove a digest and restart the API to rotate or revoke a key. Never reuse a workspace name for an unrelated team.
3. Set `CORS_ORIGINS` to the exact browser origins, for example `["https://mnemora.harshakurtkoti.in"]`. Set the frontend's `NEXT_PUBLIC_API_URL` to the HTTPS backend origin before building. No workspace credential belongs in the frontend configuration.
4. Open the web app and enter the private key. Reload or lock the tab to clear the in-memory session. API clients send `Authorization: Bearer <key>`. Check the resolved role with `GET /api/v1/session`.

Viewers can query the model, inspect passages and read workspace history, diagnostics and document metadata. Editors can also upload documents. A pending filename returns 409. The worker rejects names already indexed in that workspace. These are shared capabilities, with no individual user accounts or automatic expiry. Keep keys private and control model usage separately.

Named workspaces use separate Qdrant collections (`rag_ws_<workspace>`) and separate keyword indexes. The application creates an additional SQL table, `workspace_queries`. The old local collection and historical unscoped SQL rows stay separate. Existing documents must be uploaded into their intended workspace. New uploads persist as passages and metadata in Qdrant. The original binary file is temporary. A local in-memory Qdrant instance loses data when stopped.

## Background uploads and live queries

The Knowledge page submits a multipart `file` to `POST /api/v1/ingest/jobs` and receives HTTP 202 with a job ID. Check `GET /api/v1/ingest/jobs/{id}` or list the latest 12 jobs at `GET /api/v1/ingest/jobs`. The page polls every two seconds while work is pending. The synchronous `/api/v1/ingest/file` endpoint remains available.

- Upload TXT, Markdown or PDF files up to 10 MiB. Split files that exceed 256 passages. Up to four jobs per workspace and twelve total may be active.
- Startup applies the Alembic queue migration using the application database connection. The database role needs schema creation privileges. SQL holds the original bytes during processing and clears the payload on success or terminal failure. Job metadata remains. Account for SQL backups when handling sensitive files.
- A single background thread wakes on submission or startup. Transient failures retry after two and four seconds, with three attempts total. Startup requeues interrupted work. Stable point IDs allow replay after an index write. Validation failures require a corrected upload. Keep one process and one replica. Never run two workers against this queue.
- A sleeping service pauses work. A health check cannot guarantee uptime. Use persistent PostgreSQL for jobs and history and persistent Qdrant for indexed passages. Redis is optional.
- The Ask page sends `{"query":"What is the policy?","stream":true}` to `POST /api/v1/query`. Each NDJSON line carries a stage, a final result with citations or an error. Clients should check for a terminal event even on HTTP 200. Omit `stream` for a single JSON response.
- Each workspace shares a rolling minute budget across both query routes (60) and both upload routes (12). HTTP 429 includes `Retry-After` for rate limits. Counters reset on restart. Configure `QUERY_LIMIT_PER_MINUTE` and `UPLOAD_LIMIT_PER_MINUTE` to fit provider quotas.
- With `REDIS_URL` configured, query vectors are cached for `EMBEDDING_CACHE_SECONDS` (default 300, zero disables). Keys hash the collection, model identity and query. Treat vectors as sensitive. Redis connection errors fall back to direct embedding. Search always reads current passages.

## Follow-up questions

Choose **Ask a follow-up** below an answer to carry up to two previous questions into a search. Review them above the input, then use **Remove context** to keep your draft and search independently. **New Search** starts a fresh turn. Reloading or locking the tab clears the in-memory links. Each submitted question still appears separately in shared workspace history.

API clients can send this body to `POST /api/v1/query` in either JSON or streaming mode.

```json
{
  "query": "What is the rate limit?",
  "previous_questions": ["How does authentication work?"],
  "stream": true
}
```

Previous questions are optional, oldest first, up to 320 characters each. Combined search text including spaces is limited to 4,096 characters. Retrieval and reranking use that combined text. The response includes `retrieval.search_text` and `retrieval.context_turns`. The generation prompt separates previous questions from the current one. Prior answers and shared SQL history are excluded. Configured embedding and generation providers receive the supplied context. Follow-ups skip legacy external query telemetry.

Run `LLM_PROVIDER=local python -m eval.followups` to compare standalone and contextual searches over 12 synthetic pairs. Both runs found the target passage in the first five results for all 12. Including the prior question moved two passages from third to first, raising MRR@5 from 0.889 to 1.000. This small diagnostic evaluates passage ranking only. It does not measure generated answer quality, topic changes or production traffic.

## Deployment boundaries

- Use one API worker. Set `APP_ENV=production`, a PostgreSQL `DATABASE_URL`, `QDRANT_URL`, the relevant Qdrant key, and `LLM_PROVIDER` plus its API key. Production rejects accidental SQLite, in-memory Qdrant and mock generation. Render is detected automatically.
- Use `/health` for liveness. `/ready` probes SQL and Qdrant, warms the authenticated workspace index and validates production model configuration. It does not call the generation provider.
- BM25 is rebuilt from Qdrant passage payloads on cold start. Memory and startup time scale with the corpus. There is no multi-worker cache invalidation. Original files are temporary. The document list is reconstructed from stored passages. Reindex older Markdown documents in a clean collection to use heading-aware splitting.
- Designed for a small, trusted workspace pilot. One process caches each active index in memory. Distributed rate limits, SSO, per-user audit trails and cloud load testing are outstanding. SQL stores query text. Named workspaces disable the legacy external query telemetry dispatcher. Configured generation and embedding providers still receive their respective inputs.
- Some older dashboard panels use illustrative topology or seeded database values. Historical `baseline.json` may contain mock results and is not a release gate.

## Retrieval experiment

The same 12 synthetic Markdown documents and 50 answerable queries were evaluated before and after adding punctuation-aware keyword matching and Markdown heading terms to BM25. The other 10 questions assess evidence rejection separately. Expected passage IDs and questions stayed fixed. The answer references are draft summaries of the synthetic corpus, independent of the deployed product.

| Method | Recall@5 before | Recall@5 after | MRR@10 before | MRR@10 after |
| --- | ---: | ---: | ---: | ---: |
| Vector | 0.933 | 0.933 | 0.866 | 0.866 |
| BM25 | 0.707 | 0.923 | 0.648 | 0.852 |
| Hybrid RRF | 0.887 | 0.923 | 0.752 | 0.873 |
| Hybrid + reranker | 0.957 | 0.957 | 0.899 | 0.899 |

The keyword change improved the first retrieval stage. The final reranked scores held steady. Hybrid Recall@10 slipped from 0.980 to 0.970. These experiments use a small development dataset. Test on independent documents before drawing conclusions about generalization or answer accuracy.

Run `LLM_PROVIDER=local python eval/retrieval_eval.py --check` to reproduce the checks used by CI. The report includes category scores, retrieval latency and per-question top reranker scores. The checks require all 60 cases, BM25 Recall@5 of at least 0.90 and MRR@10 of at least 0.82, plus reranked Recall@5 of at least 0.94 and MRR@10 of at least 0.87. These tolerances apply to this benchmark only.

An experimental minimum raw cross-encoder score of zero rejected all 10 unsupported queries but also rejected 18 of 50 answerable queries. The evaluator records those IDs. The API leaves the cutoff disabled.

## Answer validation

The query result includes `abstained` and `reason` in both JSON and streaming modes. A missing context returns `no_passages`. An explicit refusal returns `model_abstained`. An empty answer, missing citations or unknown passage IDs triggers one retry, then `invalid_response`. Generation evaluation counts invalid responses separately from correct refusals. Passage ID validation cannot establish whether every claim follows from the cited passage.
