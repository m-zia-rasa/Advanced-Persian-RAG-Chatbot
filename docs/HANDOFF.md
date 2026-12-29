# HANDOFF — read this first in a new chat

State of the project on **2026-12-23**, written at the end of the first long chat. It contains everything needed to continue **without drifting from the plan**. The repository is the source of truth; this file is the map.

---

## 0. برای مالک پروژه (دری) — چطور از این فایل استفاده کنید

1. در یک چت جدید، اتصال GitHub را وصل کنید (دسترسی خواندن کافی است) و این فایل را پیوست کنید (یا کل متنش را paste کنید).
2. پیام اول را همین بنویسید:

> «این فایل HANDOFF.md را کامل بخوان. بعد از ریپازیتوری m-zia-rasa/Advanced-Persian-RAG-Chatbot این فایل‌ها را بخوان: AGENTS.md، PROGRESS.md، IMPLEMENTATION_PLAN.md (فقط فاز فعلی)، DECISIONS.md. بعد در چند خط بگو وضعیت فعلی چیست، چه کاری از من مانده، و قدم بعدی چیست. به دری و با زبان ساده جواب بده و از نقشه منحرف نشو.»

3. پیش از شروع، این‌ها را انجام داده باشید (توضیح کامل در `docs/HUMAN_TASKS.md` §18): بستهٔ نهایی را commit و push کنید؛ `.venv` را پاک و دوباره بسازید؛ `tasks.py setup`، `up`، `migrate`، `check` را اجرا کنید؛ نتیجهٔ `check` و رنگ CI (سبز/قرمز) در GitHub → Actions را در چت جدید بنویسید.

---

## 1. Mission and V1 scope

An **evidence-grounded, multi-tenant RAG platform for Persian and Afghan Dari** (owner: RASA, a sample project «نمونه‌کار»). A customer uploads DOCX / PDF / TXT (scanned PDFs last), asks questions in Persian or Dari, and gets cited answers from approved documents or an honest "not in the documents". The customer keeps it current by swapping documents; no code change per customer.

- **V1 = Mode A only** (document Q&A). Live data/actions (orders, balance, stock) = later, separate connector layer; such questions return `requires_live_data`.
- **Languages: Persian (fa-IR) and Dari (fa-AF) only.** Pashto/English/others can be added later by configuration (D-022). Answer in Dari when possible, else Persian.
- First pilot tenant: fictional online shop «بازار آنلاین نمونه» (synthetic data). A second tiny tenant (e.g. telecom) is planned for isolation tests.
- The old Zeb Hazaragi chatbot is **an example only**, not the foundation (audit exists: `docs/audit/zeb-hazara-audit.md`).

## 2. The owner and how to work with him (rules for Claude)

- **Owner:** M. Zia Rasa, GitHub `m-zia-rasa`, company RASA. Writes **Dari**. **Reply in Dari, simple language.** Anything the owner must do himself (GitHub, Docker, Vercel, Supabase, keys, running scripts) → numbered small steps: what to type, what he should see, what to do if it fails. Technical files, code, commit messages, ADRs stay **English**. Ask at most one question at a time; propose a default.
- **Machine:** Windows 11, Dell 7400, Core i7 8th gen, 16 GB RAM, 500 GB SSD, **no GPU**; free Google Colab GPU sometimes; Docker Desktop installed; PowerShell 5.1; Python 3.12.5. Project folder: `C:\Users\Rasa\Desktop\Projects\Advanced Persian RAG Chatbot\Advanced-Persian-RAG-Chatbot` (path contains spaces — works; the folder was moved once, which broke `.venv`, see L-016).
- **Preferences stated by the owner:** free hosted LLM APIs (Hugging Face, Groq, Google AI Studio) instead of heavy local models; hosting = Docker on the laptop for development and **one cloud server with the same images for the pilot** (ADR-007 accepted); Supabase Free only for throwaway demos; **no native Dari reviewer and no glossary required** (owner reads informally, D-016); he expects some decisions (e.g. the embedding model) to change if a better one is found.
- **Delivery preference:** **bundle work** and deliver **one ZIP per milestone/phase** (not per small change), with ready-made commit messages. He dislikes repeated small manual uploads.
- **Honesty rules:** never claim something is verified unless it was run; say what was run where (sandbox vs owner's machine); label unverified things; report real test numbers.

## 3. Delivery workflow (how code reaches the repository)

- The GitHub connector in chat is **read-only** (a write test returned 403). So Claude builds in its sandbox and delivers **`Advanced-Persian-RAG-Chatbot.zip`** (folder name = repo name) via `present_files`, plus a commit message.
- Owner steps (documented in `docs/HUMAN_TASKS.md` §10): extract → copy the folder's **contents** into the project folder (show hidden items) → `git status`, `git add -A`, `git commit -m "..." -m "..."`, `git push`. Hidden files (`.github`, `.claude`, `.gitignore`) only survive via Git, not via web upload.
- Each package must include: updated `PROGRESS.md` (current step, checklist, session log), `DECISIONS.md` entries, learnings, a Dari guide section in `HUMAN_TASKS.md`, and the commit message in the reply. Never include `.env`, `data/`, `backups/`, caches or egg-info in the ZIP; run a secret scan.
- Change protocol for technical choices: problem → **research (web search / primary sources)** → evidence → `DECISIONS.md` entry → change. Weak evidence ⇒ keep the baseline.

## 4. Sandbox facts and pitfalls (Claude's tool environment)

- Works: `git clone` of the public repo, `pip`/`npm` (PyPI/npm), **`apt-get install`** (PostgreSQL 16 + pgvector, redis-server), Python 3.12, Node 22. **Not available:** Docker, Hugging Face, LLM APIs (Gemini/Groq), GPU. The **sandbox is reset between turns/sessions**: venvs, `/tmp`, running PostgreSQL/Redis disappear (files in `/mnt/user-data/outputs` persist during a chat). Start services in the same command that uses them. Tool shell may be `sh`: wrap scripts in `bash <<'EOS' ... EOS`.
- **Rebuild the test environment** (≈3 min):
  ```
  apt-get install -y postgresql postgresql-16-pgvector redis-server
  pg_ctlcluster 16 main start
  su postgres -c "psql -c \"CREATE ROLE rag_admin LOGIN SUPERUSER PASSWORD '<random>'\""
  redis-server --port 6390 --daemonize yes --save "" --appendonly no
  python3 -m venv /tmp/v && /tmp/v/bin/pip install -c constraints/lock-py312-linux.txt -e ".[dev]"
  DATABASE_URL=postgresql://rag_admin:<pw>@127.0.0.1:5432/postgres REDIS_URL=redis://127.0.0.1:6390/0 /tmp/v/bin/python scripts/tasks.py check
  ```
  (Expect 406 passed.) Sandbox uses PostgreSQL 16 / Redis 7.0; production images are PostgreSQL 18 / Valkey 9.2.2.
- **Lessons that must not be repeated:** (1) **scripted edits must `assert old in text`** — a silent `str.replace` after `ruff format` re-wrapped a list shipped a broken feature (L-015); (2) test commands through their real entry points; (3) avoid `cut -c`/`head -c` on UTF-8 output; (4) never put `#` in a `sed` expression delimited by `#`; (5) pytest nested contexts: `with pytest.raises(X), session.begin_nested():`.

## 5. Non-negotiables (N1–N15) and locked baseline

N1 evidence-first answers · N2 original text immutable, normalization non-destructive and versioned · N3 tenant + ACL enforced **before** retrieval, tenant from server-side identity only · N4 immutable revisions, atomic activation, cascading delete · N5 no silent failures (explicit document states) · N6 benchmark before choosing models/parsers/chunking · N7 retrieved text is untrusted data · N8 citations created and validated by the application · N9 Dari first-class, Dari and Persian metrics reported separately · N10 static RAG ≠ live data/actions · N11 version everything (normalizer, parser, chunker, embedding model **revision**, prompt, index generation) · N12 licence check before adopting any model/library · N13 no fake progress · N14 secrets never in git/chat/logs · N15 modular monolith + worker, no LangChain by default.

**Locked baseline:** modular monolith (+workers); Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic; PostgreSQL system of record + pgvector V1; Postgres full-text on a Persian-normalized token field + exact-identifier channel; hybrid retrieval with RRF; structure-aware parent-child chunking; Next.js RTL UI later. **Benchmark-selected (never hard-code a winner):** embedding, reranker, LLM, parsers/OCR, tokenizer (Hazm candidate), fusion variant, chunk size/overlap, evidence thresholds.

## 6. What exists in the repository (versions pinned)

Stack: PostgreSQL **18.7** + pgvector **0.8.7** (`pgvector/pgvector:0.8.7-pg18`; pgvector 1.0.0 not adopted yet), Valkey **9.2.2**, SQLAlchemy 2.1.10, Alembic 1.20.1, psycopg 3.3.10 (LGPL, reviewed), pydantic 2.14.4, FastAPI 0.168.0, uvicorn 0.58.0, PyJWT 2.15.1, **httpx2** 2.18.1, Celery 5.7.0, redis-py 8.2.1, pytest 9.2.0, ruff 0.17.7, mypy 2.4.1 (strict). Lock file: `constraints/lock-py312-linux.txt`.

Code (`packages/`): `rag.core` (settings, enums), `rag.db` (models, migrations 0001–0003, `rls`, `provision`, shared session factory), `rag.tenancy` (tokens: dev_local + OIDC verifiers; identity; RBAC matrix; group ACL filter), `rag.api` (app factory, `/health`, `/ready`, request ids, error handlers, dependencies), `rag.audit`, `rag.storage` (ObjectStore + filesystem backend), `rag.worker` (Celery app, `TenantTask`, idempotent jobs), `persian_dari` (empty skeleton, Phase 2).
Tooling: `scripts/tasks.py` (**single command registry**): `setup, lint, format, typecheck, test, check, licences, secrets, api, worker, env-init, env-fix, up, ps, logs, down, stack-check, db-check, migrate, db-backup, db-restore <file>, reset`; `scripts/devstack.py`, `licences.py`, `scan_secrets.py`; `.github/workflows/ci.yml` (**not yet run on GitHub**); `infra/docker-compose.yml` (host ports 55432/56379, 127.0.0.1 only).
Data/docs: synthetic shop corpus (`evals/corpus_synthetic/shop`: 2 DOCX, 2 PDF, 2 TXT + `FACTS.md` with ground truth and traps), **50-case seed eval set** (`evals/datasets/seed_v0.jsonl/.md`), schemas and templates (`docs/templates/`), `.claude/` (6 skills, 7 slash-commands), research notes, threat model (27 threats), requirements (22 FR, 12 NFR, 12 assumptions, 14 risks), ADRs, phase reports, backup baseline.

## 7. Plan status

Plan = `IMPLEMENTATION_PLAN.md` (v1, 108 step cards; source references `[V0 §n]`, `[RM §n]` in `docs/reference/`). Milestones: **M1** after Phase 6, **M2** after Phase 8, **M3** after Phase 10.

| Phase | Status |
|---|---|
| 0A Bootstrap | done |
| 0 Audit, discovery, architecture freeze | done, **Gate 0 PASS** (0.2 optional, 0.4 owner read-through of `evals/datasets/seed_v0.md` still optional) |
| 1 Platform foundation, identity, tenancy | steps 1.1–1.9 built; 1.1–1.3 verified on the owner's machine (85 tests, PG 18.7); **406 tests green in the sandbox**; **Gate 1 open**: owner's full run on PostgreSQL 18 + Valkey and first GitHub CI run |
| 2–10 | not started |

Remaining roadmap (step IDs/titles; details in the plan file):
- **2** Persian/Dari language engine + eval harness: 2.1 `persian_dari` skeleton + versioned `NormalizerSpec` · 2.2 Unicode/char transforms (Yeh/Kaf, tatweel, diacritics, bidi) · 2.3 ZWNJ, digit variants, **protected identifiers** (SKU-1001, USSD `*123#`, phones, dates) · 2.4 offset mapping to original · 2.5 tokenization adapter + Hazm evaluation (RESEARCH, RUN-LOCALLY) · 2.6 locale profiles fa-AF/fa-IR + optional glossary (empty valid) · 2.7 mixed-script + language detection · 2.8 evaluation harness (JSONL schema, Recall/MRR/nDCG, fa-AF vs fa-IR splits) · 2.9 report + Gate 2.
- **3** Ingestion: 3.1 DocumentArtifact · 3.2 upload API + validation/quarantine · 3.3 ingestion state machine + worker · 3.4 TXT · 3.5 DOCX · 3.6 digital PDF (**PyMuPDF is AGPL → benchmark only; test pypdfium2, pdfminer.six/pdfplumber, Docling; lam-alef text-layer defect L-001**) · 3.7 scan detection + OCR route · 3.8 parser/OCR benchmark on real files · 3.9 quality gate · 3.10 review API · 3.11 fixtures · 3.12 gate.
- **4** Chunking + indexes: 4.1 chunk schema · 4.2 parent-child chunker · 4.3 duplicates · 4.4 embedding interface + registry · 4.5 lexical index · 4.6 pgvector/HNSW + index generations · 4.7 embedding benchmark (Colab) · 4.8 chunking ablation · 4.9 re-index/consistency/rollback · 4.10 gate.
- **5** Retrieval: 5.1 query adapter + QueryPlan · 5.2 classification · 5.3 decomposition · 5.4 conversation references · 5.5 exact-ID retrieval · 5.6 dense+lexical with mandatory filters · 5.7 RRF · 5.8 parent expansion/packing · 5.9 reranker benchmark · 5.10 evidence gate calibration · 5.11 ablations · 5.12 gate.
- **6** Generation: 6.1 LLM adapter · 6.2 prompt registry + `RAGResponse` · 6.3 context builder · 6.4 answer policies per evidence outcome · 6.5 citations (app-generated, ACL re-check) · 6.6 validators · 6.7 compound answers · 6.8 LLM benchmark (Dari fluency) · 6.9 red-team set · 6.10 minimal e2e API/CLI (**M1**) · 6.11 gate.
- **7** Admin lifecycle: admin API, revisions + atomic activation, cascade delete, folder sync, reconciler, failure-mode tests, gate.
- **8** UI/API: RTL Next.js scaffold, chat UI, citation cards, admin UI, tenant admin, public API v1, widget, connector contract, gate (**M2**).
- **9** Hardening: security suite, injection tests, Persian/Dari QA + full eval (300–500 cases), observability, load tests, backup/restore drills, SLOs/runbooks, gate.
- **10** Pilot: tenant + documents, native validation, feedback loop, licence/SBOM, onboarding runbook, quotas/support, handover, gate (**M3**).

## 8. Decision register (details in `DECISIONS.md`)

D-001 V0 plan is the base, RM docx merged · D-002 Phase 0A · D-003 steps + milestones · D-004 unified document state machine · D-005 evidence-gate → response status mapping · D-006 eval-set ladder 30–50 → ≥150 → 300–500 · D-007 chunk overlap decided by ablation · D-008 scanned PDF sequenced last · D-009 folder convention · D-010 official EmbeddingGemma card · D-011 candidates start UNVERIFIED (dated) · D-012 agent docs English / human guide Dari · D-013 frozen reference copies · D-014 ADR-007/008 opened · D-015 stale section numbers in V0 §2.1 · **D-016 no native reviewer/glossary optional** · D-017 pilot tenant = shop · D-018 free hosted LLM APIs for dev (synthetic data only) · D-019 synthetic corpus with traps · D-020 Docker-based cloud/own-server packaging · D-021 old eval set = regression idea · **D-022 Persian/Dari only, old chatbot = example, step 0.2 optional** · D-023 delivery model (ZIP; direct commits blocked: 403) · **D-024 PyMuPDF AGPL** · **D-025 free-tier data rules (Gemini unpaid uses data; synthetic only)** · D-026 Python layout `packages/`, runner `tasks.py` · D-027 ADR-007 accepted, Gate 0 PASS · **D-028 MinIO retired → ObjectStore interface** · **D-029 Valkey instead of Redis** · D-030 PostgreSQL 18, pgvector pinned 0.8.7 · D-031 synchronous SQLAlchemy + psycopg 3 · D-032 uncommon host ports + `db-check` · D-033 use `127.0.0.1`, not `localhost` · D-034 identity/tenant resolution · D-035 ACL semantics · D-036 httpx2 · **D-037 RLS design + restricted runtime login** · D-038 filesystem-only object store in V1 · D-039 CI design · D-040 resilient `setup` · D-041 task registry + project preflight.

**ADRs:** 001 PostgreSQL+pgvector accepted · 002 Postgres FTS lexical accepted · 003 Celery on Valkey accepted · 004 parser/OCR strategy *proposed* (benchmark decides, permissive default) · 005 tenancy + RLS accepted · 006 auth adapters accepted (real IdP not chosen) · 007 hosting accepted · 008 LLM serving *proposed* (adapter + data-class gate) · 012 object storage accepted · **planned:** 009 default embedding (step 4.7), 010 reranker (5.9), 011 chunking defaults (4.8).

## 9. Research highlights (all dated 2026-12; `docs/research/`)

- PyMuPDF **AGPL-3.0**; permissive alternatives pypdfium2 (Apache/BSD), pdfminer.six/pdfplumber (MIT), Docling (MIT).
- Gemini **unpaid** quota: content used to improve products, human review → synthetic/public data only. Groq free: no training, ≤30-day logs, ZDR available, but ~8K tokens/min example limit (re-check live).
- Supabase Free: 500 MB, pauses after a week, no backups; Pro from $25/month.
- Embedding candidates: Qwen3-Embedding (Apache-2.0), F2LLM-v2, **Hakim** and **Tooka-SBERT-V2** (Persian-specific, licences unverified), BGE-M3 (MIT), multilingual-e5, EmbeddingGemma (Gemma terms), Octen; reranker Qwen3-Reranker (Apache-2.0). **Dari performance of all of them is unknown — our own `fa-AF` queries decide.** Persian OCR support (PaddleOCR) unproven.
- MinIO CE retired (maintenance mode, repo archived 2026); Redis ≥8 AGPL-tri-licensed → Valkey; pgvector 1.0.0 (2026-12-08) has new defaults → stay on 0.8.7 for now.
- Starlette ≥1 wants `httpx2`; FastAPI hard-requires `opentelemetry-api`.

## 10. Learnings L-001…L-016 (one line each)

L-001 PDF text layers made by LibreOffice/WeasyPrint swap lam-alef («کالا»→«کاال»), displace hamza, glue digits — don't assume "digital PDF = clean text" · L-002 sandbox network allow-list · L-003 ruff formats Markdown by default (excluded) · L-004 no `make` on Windows → `tasks.py` · L-005 reference plan's MinIO/Redis outdated — check licence/maintenance of every infra component · L-006 sandbox can run real PostgreSQL via apt · L-007 healthy container ≠ app can log in (other program on port 5432, PID 7060) · L-008 `localhost` → IPv6 timeouts made tests take 13 min · L-009 `SET LOCAL ROLE` is not a boundary for a superuser login (`RESET ROLE`) → restricted NOINHERIT runtime login · L-010 `INSERT … RETURNING` needs SELECT → audit writer uses plain INSERT · L-011 Starlette needs httpx2 · L-012 failed install produced misleading mypy errors; pip failure was transient · L-013 Celery untyped; `start_worker` works in pytest · L-014 reference implementations for audit/job writers · L-015 silent scripted edit shipped a broken task list · L-016 moving the project folder breaks `.venv`.

## 11. Quality status

- Sandbox (PostgreSQL 16 + Redis 7.0): **406 passed** (268 unit + 138 integration), ruff clean, mypy strict clean, licences reviewed (psycopg LGPL, pathspec/certifi MPL), secret scan clean; real uvicorn smoke test OK (`/health`, `/ready`); real `pg_dump`/`pg_restore` round trip kept RLS, 15 policies, append-only triggers; `setup` verified on an empty environment, on a moved folder and inside a path with spaces.
- Owner's machine: 1.1–1.3 verified (85 tests, PostgreSQL 18.7, after fixing a port clash and IPv6 slowness). **1.4–1.9 not yet fully run there** (his first runs hit the bugs above).
- Not verified anywhere yet: GitHub Actions workflow, Valkey with Celery, a real OIDC provider, Docker restore drill (planned 9.6), Dari quality of any model.

## 12. Open items and questions

- **Owner actions:** apply the final package; recreate `.venv`; run `check` on PostgreSQL 18 + Valkey; report the CI colour; optional: read `evals/datasets/seed_v0.md` and report wrong lines; optional step 0.2.
- **Open questions:** Q2 monthly budget (hosting/LLM) · Q9 licence of the repository (public repo currently has no LICENSE file) · expected users/peak concurrency · whether real customer documents may be used and under what privacy terms · whether scanned PDFs are common · cloud VM choice and prices (not researched; research before any purchase).
- **Deferred by design:** S3 object backend (D-038), real identity provider, dev task to provision the restricted runtime login, ported old Zeb eval questions.

## 13. First actions for the new chat

1. Read this file, then in the repo: `AGENTS.md`, `PROGRESS.md`, the Phase 2 section of `IMPLEMENTATION_PLAN.md`, `DECISIONS.md`, `docs/LEARNINGS.md`, `docs/phase-reports/phase-1.md`.
2. Ask the owner for the `check` output and the CI status; if green → mark **Gate 1 PASS** in `PROGRESS.md`/`phase-1.md` (next package), if red → fix first (smallest possible package).
3. Start **Phase 2, step 2.1** (research freshness only where the step is tagged RESEARCH). Reuse assets: seed eval set and `FACTS.md` traps (codes like `SKU-1001`, mixed Persian/Western digits, ZWNJ variants), the 6 synthetic documents, `docs/templates/eval-case.schema.json`, `docs/templates/glossary.schema.json`.
4. Keep bundling: build several steps, test them (rebuild the sandbox environment first), deliver one ZIP + commit message + Dari guide section, update `PROGRESS.md`/`DECISIONS.md`/`LEARNINGS.md` in the same package.

## 14. Repository map

`AGENTS.md` (agent rules) · `CLAUDE.md` · `IMPLEMENTATION_PLAN.md` (the plan) · `PROGRESS.md` (state, checklist, session log) · `DECISIONS.md` · `docs/` (`HUMAN_TASKS.md` Dari guide §1–18, `WORKFLOW.md`, `DEVELOPMENT.md`, `ARCHITECTURE.md`, `requirements.md`, `LEARNINGS.md`, `adr/`, `audit/`, `research/`, `security/threat-model.md`, `deployment/backup.md`, `phase-reports/`, `templates/`, `reference/` frozen originals) · `packages/` · `migrations/` · `scripts/` · `infra/` · `tests/{unit,integration}` · `evals/` · `.claude/` · `.github/workflows/ci.yml` · `constraints/`.
