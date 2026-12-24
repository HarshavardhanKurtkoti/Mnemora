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

Viewers can query the model, inspect passages and read workspace history, diagnostics and document metadata. Editors can also upload documents. A repeat filename returns 409. These are shared capabilities, with no individual user accounts or automatic expiry. Keep keys private and control model usage separately.

Named workspaces use separate Qdrant collections (`rag_ws_<workspace>`) and separate keyword indexes. The application creates an additional SQL table, `workspace_queries`. The old local collection and historical unscoped SQL rows stay separate. Existing documents must be uploaded into their intended workspace. New uploads persist as passages and metadata in Qdrant. The original binary file is temporary. A local in-memory Qdrant instance loses data when stopped.

## Deployment boundaries

- Use one API worker. Set `APP_ENV=production`, a PostgreSQL `DATABASE_URL`, `QDRANT_URL`, the relevant Qdrant key, and `LLM_PROVIDER` plus its API key. Production rejects accidental SQLite, in-memory Qdrant and mock generation. Render is detected automatically.
- Use `/health` for liveness. `/ready` probes SQL and Qdrant, warms the authenticated workspace index and validates production model configuration. It does not call the generation provider.
- BM25 is rebuilt from Qdrant passage payloads on cold start. Memory and startup time scale with the corpus. There is no multi-worker cache invalidation. Original files are temporary. The document list is reconstructed from stored passages. Reindex older Markdown documents in a clean collection to use heading-aware splitting.
- Designed for a small, trusted workspace pilot. One process caches each active index in memory. Rate limits, SSO, per-user audit trails, durable upload jobs and cloud load testing are outstanding. SQL stores query text. Named workspaces disable the legacy external query telemetry dispatcher. Configured generation and embedding providers still receive their respective inputs.
- Some older dashboard panels use illustrative topology or seeded database values. Historical `baseline.json` may contain mock results and is not a release gate.

## Retrieval experiment

Two local runs on 12 synthetic documents scored 50 of 60 questions. The other 10 have no expected evidence. The loader now preserves Markdown headings and the evaluator verifies that every expected chunk ID exists. Scores matched across both runs. Latency below is from the second run and excludes generation.

| Approach | Recall@5 | MRR@10 | P95 ms |
| --- | ---: | ---: | ---: |
| Vector | 0.933 | 0.866 | 28.1 |
| BM25 | 0.707 | 0.648 | 0.3 |
| Hybrid RRF | 0.887 | 0.752 | 28.3 |
| Hybrid + reranker | 0.957 | 0.899 | 228.3 |

The previous CI experiment is linked from the Evaluation tab. The indexed passages changed, so these results do not establish an equivalent improvement on unseen data or measure answer quality.
