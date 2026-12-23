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

## Deployment boundaries

- Use one API worker. Set `APP_ENV=production`, a PostgreSQL `DATABASE_URL`, `QDRANT_URL`, the relevant Qdrant key, and `LLM_PROVIDER` plus its API key. Production rejects accidental SQLite, in-memory Qdrant and mock generation. Render is detected automatically.
- Use `/health` for liveness. `/ready` probes SQL and Qdrant, warms the shared index and validates production model configuration. It does not call the generation provider.
- BM25 is rebuilt from Qdrant passage payloads on cold start. Memory and startup time scale with the corpus. There is no multi-worker cache invalidation. Original files are temporary. The upload list is session-only. Reindex older Markdown documents in a clean collection to use heading-aware splitting.
- This is a single-workspace prototype. Keep it private or use public demo data behind an access-controlled proxy. Authentication, tenant separation, rate limits, durable upload jobs and cloud load testing are outstanding. Query history stores text. Disable external trace forwarding with `ENABLE_MONITORING_TELEMETRY=false` for sensitive inputs.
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
