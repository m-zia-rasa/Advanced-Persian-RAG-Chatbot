# PROGRESS.md — Living project state (the agent's working memory)

> Update at the end of every session. Keep it short and factual. Never put secrets here.

## Current state

- **Current phase:** 3 — document ingestion, parsing, OCR, quality control (Gate 2 PASS 2026-12-31)
- **Current step:** 3.3 — job state machine and idempotent worker
- **Last completed step:** 3.2 (631 tests with a database; built, waiting for the owner's check and CI). Open: PDF page limit (3.6)
- **Last updated:** 2026-12-31
- **Milestone:** none reached yet (M1 after Phase 6, M2 after Phase 8, M3 after Phase 10)

## Blockers / waiting on the owner

- Optional quick speed fix now (until the next package): in PowerShell run `(Get-Content .env) -replace '@localhost:','@127.0.0.1:' | Set-Content .env` (D-033).
- Sync the latest kit into the repo using Git (`docs/HUMAN_TASKS.md` §9): adds the audit, project profile, sample corpus incl. the 4 binary documents, eval seed set, and the hidden files `.gitignore`, `.env.example`, `.claude/**` that web upload skipped.
- Optional: grant the GitHub connector **write** permission so the agent can commit directly (D-023); a test push returned 403 on 2026-12-10.
- Optional: read `evals/datasets/seed_v0.md` and report wrong lines (step 0.4).
- Optional: step 0.2 (old-chatbot baseline).
- Repo is public for now. Before making it private again, check that the connector can still read it.

## Open questions (decide early; each needs an answer or an explicit assumption)

| # | Question | Needed by | Answer / assumption |
|---|---|---|---|
| Q1 | Available hardware for dev and pilot (GPU? RAM? OS?) | 0A.2 | ANSWERED: Windows 11 Dell laptop, i7 8th gen, 16 GB, no GPU; Colab free GPU sometimes |
| Q2 | LLM approach for dev/pilot: hosted API vs self-hosted; monthly budget | 0A.2 / ADR-008 | PARTIAL: free hosted APIs preferred; budget unknown → research (D-018) |
| Q3 | Hosting profile for dev/pilot: Docker Compose on own machine/server vs managed Postgres (e.g. Supabase) | ADR-007 | ANSWERED 2026-12-12: ADR-007 accepted (D-027); Docker Desktop already installed; laptop feasibility still verified in 1.2 |
| Q4 | First pilot tenant/domain (shop? telecom? organisation?) and expected users | 0A.2 | ANSWERED: Claude chose online shop (D-017); users unknown → assume demo scale |
| Q5 | Do real sample documents exist (5–10, anonymised)? Any scanned PDFs? | 0.4 / 3.8 | ANSWERED: Claude prepared 6 synthetic docs (D-019); no scanned samples yet; real docs later |
| Q6 | Who is the native Dari reviewer for glossary/answers? | 0.4 / 2.6 | ANSWERED: none wanted (D-016); owner reads informally |
| Q9 | Licence of the platform repository itself (proprietary / open source)? The public repo currently has no LICENSE file (= all rights reserved by default) | before making the repo a showcase or accepting contributions | — |
| Q8 | Do Pashto and English remain in scope? | 2.6 / 6.4 | ANSWERED 2026-12-09: Persian/Dari only for V1; other languages added later by the owner (design stays language-configurable) |
| Q7 | Default answer language/profile (Dari `fa-AF` vs Iranian `fa-IR`) | 2.6 | ANSWERED: accept both; answer Dari preferably, Persian acceptable |

## Stage status of the planning kit

- [x] Stage 1 — plan, agent rules, progress, decisions, workflow, human guide, frozen references
- [x] Stage 2 — skills, slash-commands, settings, templates (ADR/report/eval/glossary/profile), `.env.example`, skeleton folders (created 2026-12-09; pyproject/CI/Docker are built in Phase 1 after research)
- [ ] Stage 3 — start execution at Phase 0 (audit of Zeb-Hazaragi)

## Step checklist

Legend: `[ ]` todo · `[~]` in progress · `[x]` done (Verify passed, report written) · `[!]` blocked

**Phase 0A — Bootstrap**
- [x] 0A.1 Create repo + commit stage-1 files (repo `m-zia-rasa/Advanced-Persian-RAG-Chatbot`, public for now, 2026-12-10)
- [x] 0A.2 Fill Project Profile (`docs/PROJECT_PROFILE.md`, 2026-12-09)
- [x] 0A.3 (done 2026-12-10, commit bf34335) Install stage-2 agent kit — hidden files (`.gitignore`, `.env.example`, `.claude/**`) are still missing in the repo because web upload skips dotfiles; the agent's push failed (403). Fix: owner syncs with Git (`docs/HUMAN_TASKS.md` §9)
- [x] 0A.4 Record execution environments (`docs/WORKFLOW.md` §4, verified 2026-12-10)

**Phase 0 — Audit, discovery, architecture freeze**
- [x] 0.1 Audit Zeb-Hazaragi chatbot (PARTIAL: code read, DB definitions missing — `docs/audit/zeb-hazara-audit.md`; full close after owner supplies DB definitions in 0.2)
- [ ] 0.2 Capture baseline behaviour (OPTIONAL — D-022; skipping is fine)
- [x] 0.3 Requirements & assumptions register (`docs/requirements.md`: 22 FR, 12 NFR, 12 assumptions, 14 risks)
- [~] 0.4 Seed eval set + synthetic corpus (50 cases drafted in `evals/datasets/seed_v0.jsonl`; waiting for the owner's informal read-through of `seed_v0.md`)
- [x] 0.5 Freshness research on candidates (PARTIAL by design: licences/terms/limits verified; rest queued per step — `docs/research/candidates-2026-12.md`; flags D-024 PyMuPDF AGPL, D-025 free-tier data terms)
- [x] 0.6 Threat model (`docs/security/threat-model.md`: 25 threats mapped to steps)
- [x] 0.7 Architecture diagram + ADRs 001–008 (`docs/ARCHITECTURE.md`, `docs/adr/`; 001/002/003/005 accepted, 004/006/007/008 proposed)
- [x] 0.8 Phase 0 report + Gate 0 (PASS 2026-12-12, `docs/phase-reports/phase-0.md`)

**Phase 1 — Platform foundation, identity, tenancy**
- [x] 1.1 Repo scaffold + tooling (sandbox and the owner's Windows 11 / Python 3.12.5: ruff, mypy strict, 10 pytest tests pass; pre-commit hooks validated — `docs/DEVELOPMENT.md`)
- [x] 1.2 Dev stack (Docker Compose) — verified on the owner's machine (PostgreSQL 18.7, pgvector 0.8.7, Valkey 9.2.2, 5/5 PASS)
- [x] 1.3 DB layer + first migrations — verified on the owner's machine 2026-12-13 (PostgreSQL 18.7): migration applied, 85 tests passed (commit c27ad5d fixes). Cause of the first failure: another program on port 5432 (PID 7060). Slow tests (13 min) fixed by D-033 (88 tests, 4.5 s in the sandbox)
- [x] 1.4 Auth adapter + tenant resolution — dev_local + OIDC verifiers, identity, tenant resolution, FastAPI deps (D-034)
- [x] 1.5 RBAC + ACL interfaces — permission matrix, groups, document ACL + filter, migration 0002 (D-035)
- [x] 1.6 Row-Level Security — roles, forced RLS policies, restricted runtime login, migration 0003 (D-037)
- [x] 1.7 Tenant-isolation test suite — 70 DB tests via restricted login + 24 HTTP tests (worker-path test comes with 1.8)
- [x] 1.8 Object storage + worker skeleton — filesystem ObjectStore with contract tests, Celery app, TenantTask, idempotent job helpers, real-broker round trip (D-038)
- [x] 1.9 CI, health endpoints, audit events — GitHub Actions workflow (not yet run), `/health` `/ready`, request ids, audit writer wired into auth failures, secret scanner, backup/restore baseline (D-039, D-040)
- [x] 1.10 Phase 1 report + Gate 1 — PASS 2026-12-30 (`docs/phase-reports/phase-1.md`)

**Phase 2 — Persian/Dari language engine + eval harness**
- [x] 2.1 Package skeleton + spec versioning
- [x] 2.2 Character/Unicode transforms
- [x] 2.3 ZWNJ, digits, protected identifiers
- [x] 2.4 Offset mapping
- [x] 2.5 Tokenization adapter + Hazm evaluation
- [x] 2.6 Dari locale profile + glossary
- [x] 2.7 Mixed-script + language detection
- [x] 2.8 Evaluation harness
- [x] 2.9 Phase 2 report + Gate 2

**Phase 3 — Ingestion, parsing, OCR, quality gate**
- [x] 3.1 Canonical DocumentArtifact schema
- [~] 3.2 Upload API, validation, quarantine
- [ ] 3.3 Ingestion state machine + worker
- [ ] 3.4 TXT parser
- [ ] 3.5 DOCX parser
- [ ] 3.6 Digital PDF parser
- [ ] 3.7 Scan detection + OCR route
- [ ] 3.8 Parser/OCR benchmark on real files
- [ ] 3.9 Quality gate
- [ ] 3.10 Review data model + preview API
- [ ] 3.11 Parser regression fixtures
- [ ] 3.12 Phase 3 report + Gate 3

**Phase 4 — Chunking, embeddings, indexes**
- [ ] 4.1 Chunk schema + metadata contract
- [ ] 4.2 Parent-child chunker
- [ ] 4.3 Duplicate handling
- [ ] 4.4 Embedding interface + model registry
- [ ] 4.5 Lexical index
- [ ] 4.6 pgvector + HNSW + index generations
- [ ] 4.7 Embedding benchmark
- [ ] 4.8 Chunking ablation
- [ ] 4.9 Re-index / consistency / rollback commands
- [ ] 4.10 Phase 4 report + Gate 4

**Phase 5 — Retrieval**
- [ ] 5.1 Query adapter + QueryPlan
- [ ] 5.2 Classification + ambiguity
- [ ] 5.3 Conditional decomposition
- [ ] 5.4 Conversation reference resolution
- [ ] 5.5 Exact-identifier retrieval
- [ ] 5.6 Dense + lexical retrievers with filters
- [ ] 5.7 Fusion (RRF) + alternatives
- [ ] 5.8 Parent expansion + context packing
- [ ] 5.9 Reranker adapter + benchmark
- [ ] 5.10 Evidence gate + calibration
- [ ] 5.11 Ablations + failure analysis
- [ ] 5.12 Phase 5 report + Gate 5

**Phase 6 — Generation**
- [ ] 6.1 LLM provider adapter
- [ ] 6.2 Prompt registry + answer schema
- [ ] 6.3 Context builder
- [ ] 6.4 Answer policies per evidence outcome
- [ ] 6.5 Citations: output, resolver, ACL re-check
- [ ] 6.6 Answer validators + bounded repair
- [ ] 6.7 Compound-answer synthesis
- [ ] 6.8 Generation model benchmark
- [ ] 6.9 Red-team + regression set
- [ ] 6.10 Minimal end-to-end API/CLI
- [ ] 6.11 Phase 6 report + Gate 6 (**M1**)

**Phase 7 — Admin lifecycle**
- [ ] 7.1 Admin API
- [ ] 7.2 Revision lifecycle + atomic activation
- [ ] 7.3 Cascading delete + invalidation
- [ ] 7.4 Folder sync adapter
- [ ] 7.5 Reconciler + repair
- [ ] 7.6 Failure-mode tests
- [ ] 7.7 Phase 7 report + Gate 7

**Phase 8 — UI, API, integrations**
- [ ] 8.1 Web scaffold + RTL
- [ ] 8.2 Chat UI
- [ ] 8.3 Citation cards + source viewer
- [ ] 8.4 Admin UI
- [ ] 8.5 Tenant administration
- [ ] 8.6 Public API v1
- [ ] 8.7 Embeddable widget
- [ ] 8.8 Business connector contract
- [ ] 8.9 Phase 8 report + Gate 8 (**M2**)

**Phase 9 — Hardening**
- [ ] 9.1 Security suite
- [ ] 9.2 Injection + poisoned-document tests
- [ ] 9.3 Persian/Dari QA + full evaluation
- [ ] 9.4 Observability
- [ ] 9.5 Load + capacity tests
- [ ] 9.6 Backup/restore + rollback drills
- [ ] 9.7 SLOs, security report, runbooks
- [ ] 9.8 Phase 9 report + Gate 9

**Phase 10 — Pilot, release, onboarding**
- [ ] 10.1 Pilot tenant + real documents
- [ ] 10.2 Native validation
- [ ] 10.3 Feedback loop + gold-set update
- [ ] 10.4 Final licence/SBOM/registry
- [ ] 10.5 Onboarding runbook + tenant template
- [ ] 10.6 Quotas, metering, support model
- [ ] 10.7 Deployment guide, release notes, limitations, handover
- [ ] 10.8 Phase 10 report + Gate 10 (**M3**)

## Session log (newest first; one line each)

- 2026-12-31 — Gate 2 PASS. Built 3.1 (DocumentArtifact 1.0) and 3.2 (upload API, validation, quarantine; D-048, D-049). Open: PDF page limit (3.6), no malware scanner, no new-revision upload.
- 2026-12-30 — Gate 1 PASS (CI 406 passed on 060346e after the `.gitignore` fix, L-017). Built 2.1–2.4: `persian_dari` normalizer 1.0.0 (D-042). Known gaps: rule-based baseline tokenizer only; ezafe `خانه‌ی` does not match `خانه`; `Wi-Fi` splits in two; synthetic tests only.

- 2026-12-23 — Owner ran package 1.8–1.9 (commit 7bbc2c2): `Unknown task 'setup'` (my silent-edit bug, L-015) and `No module named 'rag'` (moved folder, L-016). Fixed: task registry + 41 wiring tests + project preflight (D-041); verified real `setup` on empty/moved/space-containing paths; 406 tests green. Chat closed; handoff file `docs/HANDOFF.md` written for a new chat.
- 2026-12-21 — Owner's pip install failed on Windows (opentelemetry-api not found) → `setup` task + preflight (D-040, L-012). Built 1.8 (object store, Celery tenant tasks, idempotent jobs) and 1.9 (CI workflow, /health, /ready, request ids, audit events, secret scanner, backup baseline verified by a real dump/restore). 365 tests green in the sandbox and in a fresh venv installed from the lock file; real uvicorn smoke test OK. Gate 1 report written.
- (earlier) — Owner pushed 1.4–1.7 (commit 319ff76); install and type-check failed on his machine because pip could not fetch a dependency.
- 2026-12-14 — Steps 1.4–1.7 built: token verifiers, identity/tenant resolution, RBAC matrix, groups + document ACL, migrations 0002/0003 (forced RLS, roles rag_app/rag_auth), restricted runtime login, FastAPI deps; 266 tests green on PostgreSQL 16 in the sandbox (warnings as errors). Findings: RESET ROLE escape with superuser login (L-009), RETURNING needs SELECT (L-010), Starlette needs httpx2 → D-036. Decisions D-034..D-037.
- 2026-12-13 — Owner ran db-check/reset/env-init: cause was another program on 5432 (PID 7060); all 6 stack checks and 85 tests passed on PostgreSQL 18.7 but took 13 min because of IPv6 `localhost` timeouts → D-033 (127.0.0.1 URLs, env-fix, connect_timeout), 3 new tests (88). Step 1.3 closed. Starting 1.4; delivering 1.4–1.7 as one bundle (owner prefers fewer, larger deliveries).
- 2026-12-12 — Owner's step-1.3 run (commit ae5837d): migrate failed with `password authentication failed for user rag_admin` from Windows; 27 DB tests skipped. Root cause unconfirmed (other program on port 5432 or old volume password). Added db-check, host-login check in stack-check, friendly migrate, fail-not-skip for auth errors, new default ports 55432/56379 (D-032, L-007); 9 new tests (85 total, green in sandbox).
- 2026-12-12 — Owner verified step 1.2 (all checks PASS, commit c617f34). Step 1.3 built: SQLAlchemy 2.1 models, Alembic 0001 with composite tenant FKs, CHECKs from shared enums, immutability/append-only triggers; installed PostgreSQL 16 + pgvector in the sandbox, so DB tests now run for real here (76 passed); mutation check proves the trigger tests bite; licence inventory script (psycopg LGPL reviewed).
- 2026-12-12 — Owner confirmed step 1.1 on Windows (commit 1000ded). Step 1.2 built: compose (PostgreSQL 18 + pgvector 0.8.7, Valkey 9.2.2), env-init/up/stack-check/down/reset tasks, 20 new tests. Research changed three baseline items: MinIO CE retired → ObjectStore interface + filesystem default (D-028, ADR-012); Redis ≥8 AGPL → Valkey (D-029); pgvector 1.0.0 too new → pin 0.8.7 (D-030).
- 2026-12-12 — Gate 0 PASS (ADR-007 accepted, D-027). Step 1.1 done: pyproject with exact pins, `rag.core.config` (validated settings, secrets masked), 10 unit tests, `scripts/tasks.py` runner (no `make` on Windows), pre-commit config validated, lock file, D-026; ruff formats Markdown by default → excluded (L-003).
- 2026-12-10 — 0.7 done: ARCHITECTURE.md (logical + deployment diagrams) and ADR-001..008. Proposed hosting (ADR-007): Docker Compose on laptop for dev + one cloud VM with the same images for pilot; Supabase Free only for throwaway demos. Awaiting owner confirmation, then Gate 0 report (0.8).
- 2026-12-10 — 0.5 research done: PyMuPDF is AGPL (D-024); Gemini free tier uses data for improvement → synthetic only (D-025); Groq free terms better but ~8K tokens/min; Supabase free = 500 MB/pauses after 1 week; new Persian embedding candidates (Hakim, Tooka-SBERT-V2, F2LLM-v2, Octen). Next: 0.7 ADRs.
- 2026-12-10 — Owner pushed commit bf34335 (kit sync); verified on GitHub. Wrote requirements/assumptions/risks (0.3) and the threat model (0.6). Next: 0.5 research (web), then 0.7 ADRs → Gate 0.
- 2026-12-10 — Delivery model D-023 (direct commits) attempted: test push failed with 403 (read-only connector) → fallback = whole project kept in the sandbox, ZIP + commit messages per phase. Sandbox facts verified (clone/pip OK; no Docker/Postgres; HF and LLM APIs blocked). Repo holds an older kit version and lacks hidden files → one-time Git sync requested (HUMAN_TASKS §9).
- 2026-12-10 — Delivery model changed to direct commits (D-023). Sandbox facts verified (clone/pip OK; no Docker/Postgres; HF and LLM APIs blocked). Dotfiles pushed to repo by the agent. Repo found to hold an older kit version → owner asked to upload the latest ZIP once.
- 2026-12-09 — Owner decisions: V1 = Persian/Dari only; the old chatbot is just an example, not the foundation; step 0.2 made optional (D-022). Kit re-delivered as one ZIP.
- 2026-12-09 — 0.1 audit written (10 findings; key: no document lifecycle, identifiers damaged by normalizer, chatbot DB objects not in repo, unvalidated citations). Old ≈45-question eval set earmarked as regression baseline (D-021). Repo `m-zia-rasa/Advanced-Persian-RAG-Chatbot` still invisible to the GitHub connector (404; owner says private + all repos selected) — kit must be delivered as ZIP until fixed.
- 2026-12-09 — 0.4 drafted: 50 seed eval cases (44 fa-AF, 6 fa-IR; 1 conflicting, 2 live-data, 2 not-in-corpus, 1 ambiguous, 2 injection, 4 arithmetic) validated against schema; GitHub connector could not see the owner's new repo (404 / not in search) — need exact repo name or access.
- 2026-12-09 — 0A.2 done: Project Profile written from owner's answers; synthetic shop corpus (6 docs + FACTS.md) created; decisions D-016..D-020; L-001 (PDF text-layer artifacts) recorded.
- 2026-12-09 — Stage 2 kit created (6 skills, 7 slash-commands, settings, templates, eval examples, skeleton folders). Single combined package `persian-dari-rag-kit.zip` replaces the stage-1 zip.
- 2026-12-09 — Stage 1 planning kit created (plan v1, AGENTS, DECISIONS, WORKFLOW, HUMAN_TASKS, frozen references).

## Learnings / gotchas (append as discovered)

- L-001: synthetic PDFs have lam-alef/hamza/digit extraction artifacts — see `docs/LEARNINGS.md`.
