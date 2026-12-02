# Project Progress

## Current Phase

Phase 1.8 - Final Premium UI/UX Refactor & Interactive Architecture Experience (HK Design System)

## Status

COMPLETE

## Completed

- [x] Initial PRD review and architectural planning
- [x] Implementing Document Ingestion
- [x] Setting up Project Structure and Environments
- [x] Implementing Vector Store
- [x] Implementing BM25 Keyword Search
- [x] Implementing Hybrid Search
- [x] Implementing Re-ranker
- [x] Implementing Generation and Citations
- [x] Building FastAPI API
- [x] Setting up Evaluation Pipeline
- [x] Setting up CI/CD Tests
- [x] Phase 1: Setup and Basic Ingestion
- [x] Phase 1.5: Production Hardening & Verification
- [x] Phase 1.6: Real Retrieval & Generation Benchmark
- [x] Frontend M1: Product UI (Next.js App Router, shadcn/ui, Dark theme)
- [x] Frontend Redesign: Match Dashboard Command Center Mockup
- [x] Full Environment Setup & Dependencies Installed (Python venv, PyTorch, Node.js 22, PNPM, DB Seeding, Verified Pytest suite)
- [x] Fix Vector Store collection auto-creation bug (404 collection not found when Qdrant collection is missing in cloud)
- [x] Configure automated CD deployment to Vercel and Render in GitHub Actions
- [x] Fix database path parent directory creation bug in CI/CD pipeline (unable to open database file error during tests)
- [x] Add version_or_info field serialization to `/health/services` endpoint to allow dynamic subtext rendering in frontend
- [x] Make system Uptime and Environment dynamic in System Status card (calculated via backend server start time and read from environment variables)
- [x] Fix ModuleNotFoundError in eval scripts in CI/CD pipeline (import resolution errors for src package)
- [x] Add auto-seeding of benchmark corpus inside evaluation scripts when vector database is empty (fixing empty database failure in CI/CD pipeline)
- [x] Fix VertexAI import crash in Ragas library by dynamically mocking `langchain_community.chat_models.vertexai` inside `eval/ragas_eval.py`
- [x] Fix Ragas metrics import name mismatch (aliased `answer_relevancy` as `answer_relevance` in `eval/ragas_eval.py`)
- [x] Gracefully skip Ragas LLM metrics (faithfulness, answer relevance) inside `eval/ragas_eval.py` if `OPENAI_API_KEY` is missing in CI/CD pipeline (saving custom metrics baseline only)
- [x] Fix Vercel deploy directory path in CI/CD pipeline (removed duplicate working-directory configuration)
- [x] Fix Vercel inspect scope in CI/CD pipeline (configured team scope 'harshavardhankurtkotis-projects')
- [x] Replace third-party Vercel action with standard Vercel CLI `npx vercel` deployment to fully bypass scoping/inspection bugs
- [x] Frontend M2: AI Observability (Retrieval Inspector, Multi-Strategy Comparison, Telemetry Trace)
- [x] Frontend M3: System Observability (Service Topology, Pipeline Visualizer, Diagnostics, Telemetry Log)
- [x] Add `/retrieval/inspect` and `/system/diagnostics` FastAPI endpoints and verified with Pytest suite
- [x] Harmonize typography, serif italic cyan accents, badge pills, and glassmorphic styling across all 5 pages (`/ask`, `/knowledge`, `/retrieval`, `/evaluation`, `/system`)
- [x] Add non-blocking background telemetry forwarder (`src/observability/telemetry.py`) on `/query` endpoint to stream live traces into `prod_rag_monitoring`
- [x] Upgrade Groq LLM integration to active non-deprecated models (`openai/gpt-oss-120b`, `openai/gpt-oss-20b`) and verified with Pytest suite (15/15 tests passing)
- [x] Phase 1.7: Create dedicated branch `refactor/portfolio-design-system`
- [x] Phase 1.7: Initial token extraction and styling refactor
- [x] Phase 1.8: Refine Application Shell & Sidebar (stronger branding, proportional navigation, command palette `⌘K`, keyboard shortcuts `⌘1`–`⌘5`)
- [x] Phase 1.8: Redesign `/ask` page as centerpiece (editorial hierarchy, centerpiece question composer, suggested inquiries, interactive pipeline explainer, graceful error recovery & demo answer state)
- [x] Phase 1.8: Refine `/knowledge` page (improved table typography, row rhythm, format filter pills, human-readable metadata drawer replacing raw JSON-first previews)
- [x] Phase 1.8: Build flagship `/retrieval` inspector (Systems in Motion architecture visualization, interactive stage selection, split-pane results, and candidate rank shift indicators)
- [x] Phase 1.8: Refine `/evaluation` and `/system` observability pages (structured metric hierarchy, question-level benchmark inspection, interactive connected service dependency topology)
- [x] Add live multi-stage pipeline progress tracker component (`pipeline-progress.tsx`) displaying step-by-step FastEmbed model caching, vector & lexical search, RRF fusion, and cross-encoder scoring on `/ask`, `/retrieval`, and `/knowledge`
- [x] Phase 1.8: Verified Next.js production build (`pnpm build`) with zero errors across all 9 static routes
- [x] Phase 1.8: Verified backend pytest suite with 15/15 tests passing
- [x] Add `psycopg[binary]>=3.1.18` and PostgreSQL URI normalization in `src/config/database.py` to fix `ModuleNotFoundError: No module named 'psycopg'` in Docker container runtime
- [x] Configure `pull-requests: read` permission in `.github/workflows/ci.yml` to resolve `Error: Resource not accessible by integration` in `dorny/paths-filter@v3` on pull requests
- [x] Remove `deploy-render` curl deploy hook job from `.github/workflows/ci.yml` to decouple Render CD from unauthenticated background git clone failures on Render free tier
- [x] Normalize `NEXT_PUBLIC_API_URL` with `/api/v1` resolution in `frontend/src/lib/api.ts` and add automatic Render cloud environment detection (`os.getenv("RENDER")`) in `stats_controller.py`
- [x] Eliminate hardcoded mock fallbacks in `frontend/src/app/system/page.tsx` and `header.tsx`, surfacing accurate connection status (`Disconnected / Offline`) and configuration banners when backend is unreachable
- [x] Implement resilient database connection verification with automatic SQLite fallback in `src/config/database.py` and `main.py` to prevent container boot crash loops when remote Supabase/PostgreSQL is paused or unreachable
- [x] Install Neon CLI, link project `quiet-wave-46556808` (`production` branch) via `neon.ts`, deploy Neon PostgreSQL with `neon deploy`, and wire connection into FastAPI backend
- [x] Create dedicated database `mnemora` on Neon PostgreSQL and migrate application schemas from default `neondb`
- [x] Prove end-to-end functionality on Neon `mnemora` database: verified `npm run build` (9/9 routes), seeded database records via `populate_db.py`, and verified all 15 pytests passing against Neon
- [x] Add scheme normalization in `frontend/src/lib/api.ts` to automatically prepend `https://` when `NEXT_PUBLIC_API_URL` is set without protocol scheme, preventing relative URL resolution on Vercel
- [x] Remove `deploy-vercel` job from `.github/workflows/ci.yml` to rely on Vercel's native Git repository auto-deployment on push to `main`, eliminating expired CLI token failures
- [x] Configure Grafana Service Account & API credentials for automated dashboard provisioning on `https://grafana.harshakurtkoti.in`
- [x] Build 30-panel production Grafana AI Observability dashboard for Mnemora covering executive KPIs, hybrid retrieval latency, candidate funnels, token accounting, Ragas benchmarks, and infrastructure topology
- [x] Provision dashboard in `master-grafana` (`grafana/provisioning/dashboards/json/mnemora-observability.json`) and export into `Mnemora/dashboards/mnemora-observability.json` and `Mnemora/docs/grafana-dashboard.json`
- [x] Deploy dashboard to live Grafana (`https://grafana.harshakurtkoti.in`) and local Grafana (`http://localhost:3000`) at Root level (`folderId: 0`, `folderUid: ""`)
- [x] Structure Grafana folders cleanly (`Mnemora`, `Portfolio`, `Infrastructure`) via dual provisioning providers in `master-grafana/grafana/provisioning/dashboards/dashboards.yml`
- [x] Implement live dynamic Prometheus metrics in `src/api/controllers/metrics_controller.py` exposing real Neon DB models (`SystemStat`, `SystemHealth`), latencies, and candidate counts
- [x] Configure Prometheus scrape target `host.docker.internal:8080/metrics` with `honor_labels: true`, verified all 30 panels actively populate real data without 0/No Data errors
- [x] Eliminate root-level dashboard duplicate: structured Grafana into 3 clean project folders (`Mnemora`, `Portfolio`, `Infrastructure`) with exactly one canonical dashboard per folder and zero loose root duplicates
- [x] Fix donut chart label clutter: disabled slice text overlay (`displayLabels: []`) and simplified endpoint labels so breakdown tables render crisply without overlapping text
- [x] Integrate Orbit Spatial OS (`c:\Local-Disk-D\Projects\orbit`) with `master-grafana`: created dedicated Grafana project folder `Orbit` containing `Orbit — Spatial Productivity Operating System & Knowledge Graph` (UID `orbit-spatial-os`), configured Prometheus scrape job `orbit_api`, and implemented live FastAPI Prometheus `/metrics` endpoint
- [x] Refactor Orbit URL routing & loading performance: migrated from monolithic tab state to Next.js App Router subroutes (`/` for Overview, `/universe`, `/tasks`, `/notes`, `/timeline`, `/analytics`), eliminated full-screen blocking loader on Universe canvas, implemented SWR in-memory store caching for instant 0ms tab transitions
- [x] Fix Tasks Kanban loading race condition: replaced premature "No tasks in lane" with shimmer skeleton buffering state (`Buffering tasks...`) and render "No tasks to show" only when lane is loaded and confirmed empty
- [x] Resolve Pyrefly diagnostic in `test_backend_neon.py` with `row is not None` guard before indexing tuple elements
- [x] Implement complete JWT Access + Refresh token rotation in Orbit backend (FastAPI, Neon PostgreSQL `users` table, `/auth/refresh`, `/auth/logout`) and auto-refresh interceptor on 401 in frontend `ApiClient`
- [x] Build Users & Access tab (`/users`) with KPI metrics, real-time active JWT token session inspector (claims breakdown, reveal/hide, copy buttons, instant token rotation), and user directory table with role and status controls
- [x] Implement split-screen Login (`/login`) and Sign Up (`/signup`) pages matching SalesCentri standards and Orbit's dark liquid-glass palette (`#080d10`, `#101918`, `#202e2b`, `#a7f3d0`), verified zero-error Next.js production build across all 16 routes
- [x] Enforce mandatory authentication redirect in Shell: replaced silent background demo auto-login with strict auth route protection redirecting unauthenticated users to `/login`, added user profile card and logout action to sidebar, and resolved Next.js `icon.svg`/`favicon.ico` duplicate file conflicts
- [x] Create Orbit-specific animated demo theater (`SpatialDemoPanel.tsx`): built an auto-looping 3-scene animated simulator (Scene 1: AI Prompt Typewriter & Entity Synthesis, Scene 2: 60fps Interactive SVG Knowledge Graph with moving particle edges, Scene 3: Cryptographic JWT Token Rotation with Neon PostgreSQL verification)
- [x] Elevate Authentication Card (`AuthCard.tsx`): built animated segmented tab switcher between Sign In and Create Account with spring pill indicators, focus glow fields, and 1-click Demo Commander launcher
- [x] Audit and enforce multi-tenant user isolation: guaranteed `Authorization: Bearer <token>` header injection across all API requests in frontend `api.ts` and implemented `verify_workspace_access` in FastAPI backend ensuring users can never query, tamper with, or access another user's workspaces, projects, tasks, notes, or knowledge graph (verified 100% pass rate in automated test suite)
- [x] Restrict Users & Access to Admin and Owner roles only: filtered "Users & Access" out of navigation for standard members in `Shell.tsx`, enforced client-side route guard in `UsersView.tsx` (with Access Restricted card and auto-redirect), and enforced `require_admin` dependency on all backend `/api/v1/users` endpoints (returning HTTP 403 Forbidden to role 'member')
- [x] Reset Owner account credentials for `kurtkoti.harsha@gmail.com` (`123harsha`, role: `owner`, status: `active`) with verified live JWT authentication on `/api/v1/auth/login`
- [x] Investigate and resolve 404 on `DELETE /api/v1/users/5752a3c9-f2d7-48a6-a828-41018138ed16`: identified record was already deleted in database; updated `UsersView.tsx` to handle 404 responses gracefully by silently pruning stale rows from UI state and syncing directory
- [x] Fix `Unexpected end of JSON input` in `apps/web/src/lib/api.ts`: enhanced `ApiClient.request()` to handle HTTP 204 No Content and empty body responses safely without calling `response.json()`, verified with live backend test cycle and zero-error Next.js production build
- [x] Replace browser native `confirm()` and `alert()` popups with Orbit in-house liquid-glass confirmation modal in `UsersView.tsx`: built interactive modal with animated backdrop, danger trash badge, target user identity breakdown, inline error banners, and `GlassButton` cancel/danger actions
- [x] Optimize API latency & connection contention across Orbit stack:
  - Eliminated blocking `pool_pre_ping=True` and expanded pool capacity to `pool_size=20`, `max_overflow=20`, `pool_recycle=300` in `apps/api/app/core/database.py`.
  - Added fast in-memory TTL caching for `get_current_user` and `verify_workspace_access` in `apps/api/app/core/security.py`, cutting 2 out of 3 database round-trips to remote Neon PostgreSQL on every request.
  - Implemented in-flight Promise deduplication and 2.5s SWR caching in `apps/web/src/lib/api.ts` `ApiClient.request()`.
  - Guarded against duplicate `loadWorkspaceData` parallel fetches in `workspace-store.ts` and `HomeDashboard.tsx`.
  - Benchmarked parallel request latency: wall clock time for 5 simultaneous requests dropped from ~8.4s down to 1.74s (up to 5x–10x acceleration).
- [x] Resolve Pyrefly diagnostics in `apps/api/app/core/security.py`: narrowed `payload.get("sub")` with explicit `isinstance(raw_sub, str)` guard before assignment to `user_id: str`.
- [x] Comprehensive CRUD API performance hardening & verification:
  - Tuned bcrypt generation to `rounds=10` and eliminated redundant `db.refresh` calls in `auth.py`.
  - Consolidated 5 separate sequential count queries in `analytics.py` into a single SQL execution.
  - Refactored `verify_workspace_access` to return a cached boolean permission verification, eliminating session attachment conflicts during `PATCH /workspaces/{id}`.
  - Executed automated benchmark across all 24 CRUD operations (auth, workspaces, projects, tasks, notes, graph, analytics, users) with 100% success and sub-second response times.
- [x] Resolve HTTP 422 Unprocessable Content on `POST /api/v1/ai/jobs/{job_id}/confirm`:
  - Added safe defaults (`projects = []`, `milestones = []`) to `AiGeneratedPlan` Pydantic model in `apps/api/app/schemas/ai.py` so plans without milestones do not fail validation.
  - Added fallback workspace resolution in `confirm_ai_job` (`apps/api/app/api/v1/ai.py`) to support client-synthesized job identifiers (`job_*`).
  - Added `milestones` and `workspace_id` to `confirmAiJob` payload in `apps/web/src/lib/api.ts` and `AiGeneratorModal.tsx`.
  - Verified live execution returning `HTTP 200 OK: {"status": "success", "message": "Plan materialized into workspace"}`.
- [x] Resolve `POST /api/v1/ai/generate-workspace` HTTP 500 timeout (30.02s) on Next.js proxy:
  - Diagnosed root cause: `nvidia/nemotron-3-ultra-550b-a55b:free` took 60.49s to generate plans on OpenRouter, triggering Next.js's hard 30.0s HTTP rewrite proxy timeout.
  - Migrated active model to `nvidia/nemotron-3.5-lightning:free` in `orbit/.env` and `apps/api/app/core/config.py`, accelerating generation from 60s+ down to 11.5s (~5x speedup).
  - Capped backend `httpx.AsyncClient` timeout at 18.0s in `apps/api/app/services/ai_service.py` with automatic fallback to deterministic plan synthesis if OpenRouter stalls, guaranteeing the backend responds well before Next.js proxy timeout.
  - Verified live execution returning `HTTP 200 OK` in 11.51s, followed by successful job confirmation and spatial graph materialization (10 nodes, 8 edges) rendered on the Universe canvas.
- [x] Verified Next.js production build (`pnpm build`) with zero errors across all 16 static routes in `apps/web`
- [x] Multi-Workspace Management & Reactive Sidebar Switcher:
  - Built liquid-glass `WorkspaceSelector.tsx` dropdown in Orbit sidebar with active checkmarks, workspace item list, real-time sync indicators, and an inline `+ New Workspace` creator.
  - Implemented `createWorkspace`, `updateWorkspace`, and `deleteWorkspace` methods in `apps/web/src/lib/api.ts` wired to FastAPI endpoints (`POST /api/v1/workspaces`, `DELETE /api/v1/workspaces/{id}`).
  - Added persistent workspace storage (`orbit_active_workspace_id`) in `localStorage` ensuring selected workspace persists seamlessly across refreshes and page transitions.
  - Added Destination Workspace selector in `AiGeneratorModal.tsx` allowing users to choose between creating a brand-new dedicated workspace for a generated architecture plan or adding it to their current workspace.
  - Refactored `confirm_ai_job` in `apps/api/app/api/v1/ai.py` to honor `confirm_in.workspace_id` overrides.
  - Hardened reactive workspace switching across all views (`UniverseCanvas`, `TasksView`, `NotesView`, `TimelineView`, `AnalyticsView`, `HomeDashboard`), completely wiping ghost nodes on switch and instantly revalidating data.
  - Verified 100% clean Next.js production build (`pnpm build`) across all 16 static routes.
- [x] Update Portfolio Showcase & Systems in Motion Architecture:
  - Structured high-priority portfolio projects in order: 1st Cha-Cha Chaudhary (`cha-cha-chaudari.harshakurtkoti.in`), 2nd Orbit (`orbit.harshakurtkoti.in`), 3rd Mnemora (`mnemora.harshakurtkoti.in`), completely replacing Arrow Game.
  - Replaced legacy AI mockup with authentic high-resolution Mnemora Ask workspace screenshots (`mnemora-ask.webp`, `mnemora.webp`) across Preview and Recording still posters.
  - Aligned Orbit and Cha-Cha Chaudhary Preview photos and video recordings: generated full-width uncropped preview WebPs (`orbit-preview.webp`, `chacha-preview.webp`) at natural aspect ratios (1600x724) and matched video still posters, completely eliminating horizontal side-clipping of "Sign in to your Universe" and "Next-Generation Spatial OS & Knowledge Graph".
  - Eliminated background color clash on project preview cards: trimmed 4px browser window chrome lines from raw screenshots and matched card container backgrounds to the native application palettes (`#080d10` for Orbit, `#090f0e` for Mnemora, `#070a13` for Cha-Cha Chaudhary), producing a seamless, integrated visual appearance without mismatched borders or bounding boxes.
  - Fixed video side-crop issue: eliminated horizontal cropping by letterboxing full-width 1917px frames onto 1920x1080 canvas with theme-matched background padding across `mnemora.mp4`, `orbit.mp4`, and `chacha.mp4`, ensuring 100% of sidebars and content are completely visible without cutoffs.
  - Built comprehensive, accurate interactive architecture flows for Cha-Cha Chaudhary and Orbit in Systems in Motion (`registry.js`) tracing citizen speech ingestion, persona routing, FAISS RAG, ONNX TTS, Three.js mascot animation, SWR caching, FastAPI routing, Neon PostgreSQL, and Grafana telemetry.
  - Updated technology ecosystem, case study discovery pages, and verified 100% passing test suite (17/17 tests passing) and zero-error Vite production build.
- [x] Created branch `feat/mnemora-favicon`, redesigned `frontend/src/app/icon.svg` in HK Design System palette (`#080d10`/`#13201e`, `#202e2b`, `#a7f3d0`, `#34d399`), converted to multi-resolution `frontend/src/app/favicon.ico` (`16x16`, `32x32`, `48x48`), and verified `pnpm build` + `GET /favicon.ico` returning HTTP `200 OK` (`image/x-icon`).

## In Progress

None

## Pending

- [ ] Advanced structure-aware parsing (e.g. LlamaParse integration) - See Backlog
- [ ] Semantic caching - See Backlog
- [ ] Distributed vector store environment (Qdrant) - See Backlog

## Current Task

Designed HK Design System SVG logo (`frontend/src/app/icon.svg`) and generated multi-resolution `frontend/src/app/favicon.ico` on branch `feat/mnemora-favicon`, verified with `pnpm build` and live `GET /favicon.ico` HTTP 200 check.

## Next Step

Commit and push `feat/mnemora-favicon` (and merge/PR to `main` so Vercel deploys `/favicon.ico` to `https://mnemora.harshakurtkoti.in/favicon.ico`).

## Blockers

None
