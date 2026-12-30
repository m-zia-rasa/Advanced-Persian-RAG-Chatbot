# Persian / Dari RAG Platform — Execution Plan v1

**Status:** active · **Version:** 1.0 · **Date:** 2026-12-09
**Supersedes (as the execution document):** `docs/reference/IMPLEMENTATION_PLAN.v0.md`
**Language of this file:** English (agent-facing). Human-facing guides are in Dari (`docs/HUMAN_TASKS.md`).

---

## 0. How to use this plan

### 0.1 Document hierarchy (highest wins on conflict)

1. `AGENTS.md` — operating rules for any agent working in this repo.
2. `IMPLEMENTATION_PLAN.md` (this file) — what to build, in what order, with what gates.
3. `DECISIONS.md` — decisions and every deviation from the reference documents.
4. `docs/reference/` — frozen source documents. Cite them like this:
   - `[V0 §n]` = `IMPLEMENTATION_PLAN.v0.md` (detailed technical spec, the researched plan)
   - `[RM §n]` = `02_roadmap.extracted.md` (roadmap with model/tool candidates, risks, agent contract)
   - `[ID]` = `01_idea.extracted.md` (the owner's original idea)

The reference documents were carefully researched. **This plan changes structure and ordering, not technical substance.**
Any change to a technical choice must follow the change protocol in §0.4.

### 0.2 How work is organised

- Work is split into **Phases (0A–10)**, each split into **Steps** with IDs like `3.5`.
- **One step = one working session** (a few small steps may be combined). Never start a step before the previous one is `DONE`, unless the step says it is independent.
- A step is `DONE` only when: code/docs exist, its **Verify** line passes, tests were actually run, `PROGRESS.md` is updated, and a short step report is written (template in `docs/WORKFLOW.md`).
- Each phase ends with a **Gate** (a go/no-go check). Do not enter the next phase while the gate is open, except through a written, approved exception (`DECISIONS.md`).

### 0.3 Step card format

```
N.M  Title                         [C] Claude | [H] Human | [C+H] both
Do:      what to build/produce
Out:     files / artifacts that must exist afterwards
Verify:  observable acceptance check
Refs:    [V0 §..] [RM §..]
```

Tags: `RESEARCH` = must web-search/verify current facts first (versions, licenses, model cards) and record sources in `docs/research/`.
`NEEDS-HUMAN-DATA` = blocked until the owner supplies real documents / native Dari review.
`RUN-LOCALLY` = must be executed on the owner's machine/GPU/Colab (see `docs/WORKFLOW.md` §4); the agent writes the script and reads the pasted results.

### 0.4 Change protocol (be cautious)

The technical content of the reference documents is the baseline. To remove, replace or modify a technical choice:

1. State the problem with the current choice.
2. Do `RESEARCH` (web search / primary docs / model cards); save sources + date in `docs/research/`.
3. If possible, back it with a benchmark on project data.
4. Record it in `DECISIONS.md` (ID, date, old → new, evidence, risk, rollback).
5. Only then change code/plan. If evidence is weak, **keep the baseline**.

---

## 1. Product in one page

A reusable, multi-tenant, evidence-grounded RAG platform for Persian with first-class Afghan Dari. An organisation gets a tenant, configures language/policy, uploads DOCX/PDF/TXT (incl. scans), and its users ask questions answered **only** from approved, authorised, indexed evidence, with verifiable citations. Admins can add/edit/delete documents without engineers. Reference examples: online shop (shipping, prices, policies), telecom (services, USSD, packages), organisation policies. The existing Zeb-Hazaragi chatbot is the working small reference and regression baseline. [ID] [V0 §1]

**Mode A (first release):** document-based knowledge assistant. **Mode B (later, optional):** live business data/actions through a separate authenticated connector layer — never mixed with document RAG. [V0 §1.2] [RM §3.2]

### 1.1 Non-negotiables (every step must respect these)

| # | Rule | Source |
|---|---|---|
| N1 | **Evidence-first.** Every KB-derived claim cites authorised evidence; otherwise qualify or abstain. "Any question answered correctly" is an objective, never a promise. | [V0 §1.3] |
| N2 | **Original text is immutable.** Normalization is non-destructive, versioned, with offsets back to source. | [V0 §6.1] |
| N3 | **Tenant + ACL enforced before retrieval** (query filters + Postgres RLS). Tenant comes from server-side identity, never from client input. | [V0 §4] [RM §13.2] |
| N4 | **Immutable revisions, atomic activation, complete cascading delete** (vectors, lexical rows, caches). | [V0 §9] [RM §8] |
| N5 | **No silent failures.** Every document ends in an explicit state; a suspicious/empty parse never becomes active. | [V0 §7.4] |
| N6 | **Benchmark before choosing** (embedding, reranker, LLM, parser/OCR, tokenizer, fusion, chunking). Add an advanced technique only with measured gain. | [V0 §0, §11.4] |
| N7 | **Retrieved text is untrusted data.** Security controls live outside the model. | [V0 §13.2] |
| N8 | **Citations are created and validated by the application**, never invented by the LLM. | [V0 §12.3] |
| N9 | **Dari is first-class:** separate test sets and metrics for Dari (`fa-AF`/`prs`) and Iranian Persian (`fa-IR`). | [V0 §6.4] |
| N10 | **Static RAG ≠ live data/actions.** Account/stock/price-now/payment need authenticated APIs. | [V0 §1.2] |
| N11 | **Version everything:** normalizer, parser, chunker, embedding model+revision, prompt, index generation. Never mix embedding spaces in one active index. | [V0 §8.5, §10.2] |
| N12 | **License check** before committing to any model/dependency; maintain the registry. "Open weights" ≠ "commercial-OK". | [V0 §10.3] [RM §19] |
| N13 | **No fake progress.** No mocks/hard-coded citations/TODO-only code reported as done; unverified integrations are labelled unverified. | [RM §20] |
| N14 | **Secrets never in git, chat or logs.** `.env` only; `.env.example` has names only. | [V0 §13.3] |
| N15 | **Modular monolith + worker**, typed interfaces, small custom pipeline. No LangChain/LlamaIndex by default. | [V0 §3.2–3.3] |

---

## 2. Milestones and phase map

| Milestone | Reached after | What the owner can show |
|---|---|---|
| **M1 — Grounded Q&A core** | Phase 6 | API/CLI: upload docs → ask Persian/Dari questions → cited, abstaining answers; benchmark numbers. |
| **M2 — Product surface** | Phase 8 | Chat UI (RTL), admin portal (add/edit/delete/review), public API, widget. |
| **M3 — Pilot-ready** | Phase 10 | Hardened, load-tested, documented, onboarding runbook, licence inventory. |

| Phase | Name | Key output |
|---|---|---|
| 0A | Bootstrap (new) | Repo ready, agent kit in place, project profile filled |
| 0 | Audit, discovery, architecture freeze | Zeb audit, requirements, threat model, ADRs, seed eval set |
| 1 | Platform foundation, identity, tenancy | Runnable backend, RLS, CI, isolation tests |
| 2 | Persian/Dari language engine + eval harness | `persian_dari` package, benchmark runner |
| 3 | Ingestion, parsing, OCR, quality gate | Canonical document artifact, review states |
| 4 | Chunking + index construction | Chunks, embeddings (benchmarked), dense+lexical indexes |
| 5 | Query understanding, hybrid retrieval, reranking | Retriever, evidence gate, ablation report |
| 6 | Grounded generation, citations, abstention | Answer service, validators → **M1** |
| 7 | Admin operations + document lifecycle | Add/edit/delete/rollback, reconciler |
| 8 | Chat UI, public API, integrations | UI, admin UI, widget, connector contract → **M2** |
| 9 | Security, Persian QA, load, hardening | Reports, SLOs, runbooks |
| 10 | Pilot, release, onboarding | Pilot sign-off, handover → **M3** |

Cross-cutting tracks run through **every** phase (checklist in §6): security, evaluation, observability, licensing, documentation.

---

## 3. Baseline architecture decisions

| Status | Item |
|---|---|
| **LOCKED** (change only via §0.4) | Modular monolith + background worker · Python 3.12+ (pin exact), FastAPI, Pydantic v2, SQLAlchemy 2, Alembic · PostgreSQL as system of record · pgvector as V1 vector index · PostgreSQL full-text over a **custom Persian-normalized token field** + exact-identifier fields as V1 lexical search · object storage behind an `ObjectStore` interface (filesystem backend for dev/tests; S3-compatible backend for cloud or own servers — MinIO Community Edition is retired, D-028) · Valkey (Redis protocol, BSD-3) + Celery (lighter queue allowed if justified, D-029) · small custom orchestration · Next.js/React RTL-first frontend · Docker/Compose · hybrid retrieval = dense + lexical + exact with **RRF** as baseline · structure-aware parent-child chunking as baseline [V0 §3.3] [RM §5] |
| **BENCHMARK-SELECTED** (never hard-code a winner) | Embedding model · reranker · generation LLM · parser/OCR engines · tokenizer/normalizer library (Hazm candidate) · fusion variant · chunk size/overlap/table representation · evidence thresholds · HNSW parameters |
| **OPTIONAL — only if measurement justifies** | Qdrant · OpenSearch · HyDE · multi-query · contextual compression · contextual chunking · multi-hop · model routing · Kubernetes |
| **OPEN (decide in Phase 0 via ADR + RESEARCH)** | Dev/pilot hosting profile: Docker Compose on own machine/server vs managed Postgres (e.g. Supabase) + managed object storage; LLM serving profile (hosted API vs self-hosted vLLM/Ollama) given available hardware; auth approach (OIDC/JWT adapter) |

Candidate registry (models/tools and their verification status) → **Appendix A**.

---

## 4. Reconciled specifications

Where V0 and RM differed or were incomplete, this section is authoritative (logged in `DECISIONS.md`).

### 4.1 Document state machine (merged)

```
uploaded -> validating -> (quarantined) -> parsing -> ocr_if_needed -> quality_check
  -> (review_required) -> parsed -> normalized -> chunked -> embedded -> indexed_staged
  -> approved -> active
active -> superseded (new revision activated) | deletion_pending -> deleted
Any stage -> failed (with error, retry policy) 
```
Only `approved` + fully indexed + consistency-checked revisions may become `active`. [V0 §9.1] [RM §8.2]

### 4.2 Evidence gate → response status

Internal evidence gate outcome (calibrated, never a raw cosine score) → API response `status`:

| Gate outcome | Response `status` | Behaviour |
|---|---|---|
| sufficient | `answered` | Direct answer + citations |
| partial | `partially_answered` | Answer supported parts; list `unanswered_parts` |
| conflicting | `conflicting_sources` | Show both sources, dates/versions; do not pick arbitrarily |
| insufficient | `insufficient_evidence` | Say KB lacks evidence; no gap-filling from model memory |
| stale | `stale_evidence` | State date/version limit or refuse a "current" claim |
| requires_live_api | `requires_live_data` | Use connector if configured and authorised, else explain |
| ambiguous | `clarification_needed` | Ask **one** targeted question |
| unauthorized | `access_denied` | Generic safe message; never reveal existence of restricted content |
| outside policy | `out_of_scope` | Per tenant policy |

Response contract fields (from [RM §12.1], extended): `answer_text`, `answer_language` (`fa`/`prs`/`en`/`ar`), `status`, `claims[{text, citation_ids}]`, `citations[{citation_id, document_id, revision_id, title, page, heading_path, chunk_id, quote, source_hash}]`, `unanswered_parts[]`, `warnings[]`, `trace_id`.

### 4.3 Evaluation set ladder (reconciles 30–50 / 150–300 / 300–500)

| Stage | Size | Purpose |
|---|---|---|
| Phase 0 seed | 30–50 | Start immediately; include real Dari phrasing |
| Phase 4 benchmark | ≥ 150 | Embedding/chunking selection |
| Pilot gate (Phase 9) | 300–500 | Release decision; two reviewers on high-impact cases; split by source document |

### 4.4 Starting values to *test* (not defaults to trust)

- Child chunk size: ~300–500 tokens of the **embedding model's own tokenizer**; overlap tested at **0 %** and **10–15 %**; default chosen by ablation. [RM §9.1] [V0 §8.1]
- Retrieval pools per query variant: dense top 30–50, lexical top 30–50, fused top 20–40, rerank 20–40, context 4–8 passages/parent sections. [RM §11.2]

### 4.5 Scanned PDF sequencing

V0 lists scanned PDF as mandatory V1; RM puts it in Release 1.1. **Decision:** keep it in Phase 3 but sequence it **after** DOCX/TXT/digital-PDF pass. If the pilot corpus has no scans, the OCR gate becomes "adapter works + benchmarked on sample scans".

### 4.6 Folder convention

Import convention (watched-folder adapter only; authenticated upload is primary): `knowledge_sources/tenants/<tenant-key>/{inbox/{DOCX,PDF,TXT}, processed/, rejected/}`. Folder names never define tenant identity or permissions. [RM §8.1] [V0 §1.4]

### 4.7 Release order of formats

R1: DOCX, digital PDF, TXT → R1.1: scanned/mixed PDF + OCR → R2 adapters: Markdown, HTML, CSV, JSON, XLSX, DB records. [RM §7.1]

---

## 5. Steps by phase

### Phase 0A — Bootstrap (new)

**0A.1 Create the GitHub repository and commit the stage-1 files** `[H]`
Do: follow `docs/HUMAN_TASKS.md` §1–2. Out: private repo containing everything from the stage-1 package. Verify: the agent can read `AGENTS.md` and `PROGRESS.md` from the repo. Refs: —

**0A.2 Fill the Project Profile** `[C+H]`
Do: owner answers the questionnaire in `docs/HUMAN_TASKS.md` §4; agent turns it into `docs/PROJECT_PROFILE.md`, writing every unknown as an explicit *assumption*. Out: `docs/PROJECT_PROFILE.md` (hardware/GPU, LLM provider & budget, pilot tenant/domain, language profile, deployment target, expected users, data residency, sample documents available). Verify: no questionnaire item left blank. Refs: [V0 §0 config table] [RM §18.1]

**0A.3 Install the stage-2 agent kit** `[C]`
Do: commit skills, slash-commands, settings, templates, scaffold from the stage-2 package. Out: `.claude/`, `docs/templates/`, skeleton folders. Verify: `PROGRESS.md` lists stage 2 as done. Refs: —

**0A.4 Record execution environments** `[C+H]`
Do: confirm what the agent can run itself (sandbox) vs what the owner must run (`RUN-LOCALLY`); fill the table in `docs/WORKFLOW.md` §4. Verify: table has no "unknown" rows. Refs: —

### Phase 0 — Audit, discovery and architecture freeze

**0.1 Audit the Zeb-Hazaragi chatbot (read-only)** `[C]`
Do: read repo `m-zia-rasa/zeb-hazara` (chatbot code, prompts, data files, deployment config). Trace: ingestion → preprocessing → chunking → embedding → storage → retrieval → generation → citations. List what is reusable, prototype-only, missing. **Do not copy secrets; flag any committed secret to the owner immediately.** Out: `docs/audit/zeb-hazara-audit.md`. Verify: every pipeline stage has a "what it does / file path / limitation" entry; reuse/replace table exists. Refs: [V0 §18 Phase 0] [RM §15 Phase 0]

**0.2 Capture baseline behaviour (OPTIONAL, D-022)** `[H]` `RUN-LOCALLY`
Do: the Zeb Hazaragi chatbot is only a simple example, not the foundation. If the owner wishes, run it unchanged and record 15 Q&A pairs (and export its DB definitions) to document the old behaviour. Skipping this step does not block any later step. Out: `docs/audit/zeb-baseline.md` (if done). Verify: each item has question, answer, expected behaviour. Refs: [V0 §18 Phase 0]

**0.3 Requirements and assumptions register** `[C+H]`
Do: from the Project Profile + audit, write requirements, constraints, open questions, assumptions, risk register (seed from [RM §21]). Out: `docs/requirements.md`. Verify: every unknown is an explicit assumption with an owner. Refs: [RM §18.1, §21]

**0.4 Seed evaluation set and synthetic corpus** `[C+H]`
Do: the synthetic corpus already exists (`evals/corpus_synthetic/shop/`, 6 documents, ground truth + deliberate traps in its `FACTS.md`, see D-019). Write 30–50 questions over it covering the categories in [V0 §16.1]; tag `fa-AF` vs `fa-IR` phrasing; include unanswerable, exact-code, table, compound, stale/conflicting and injection cases. Owner does an informal Dari read-through (no formal reviewer, D-016). Out: `evals/corpus_synthetic/`, `evals/datasets/seed_v0.jsonl`, `evals/README.md` (schema). Verify: ≥ 30 cases, ≥ 10 Dari-tagged, every case's gold source verified against `FACTS.md`, owner read-through recorded. Refs: [V0 §16.1] [RM §14.1]

**0.5 Freshness research on candidates** `[C]` `RESEARCH`
Do: for every candidate in Appendix A, check the current model card / docs: latest revision, **licence**, size/hardware need, Persian/Dari evidence, maintenance status; also check whether newer strong multilingual embedding/reranker/OCR options appeared since 2026-12-07; re-check PTEB per-task retrieval numbers. Out: `docs/research/candidates-2026-12.md` (source URL + date per claim); Appendix A statuses updated. Verify: no candidate left `UNVERIFIED` without a stated reason. Refs: [V0 §10] [RM §10]

**0.6 Threat model** `[C]`
Do: build from [RM §13.3] and [V0 §13]; add trust-boundary diagram, assets, attackers, abuse cases for each pipeline stage. Out: `docs/security/threat-model.md`. Verify: each threat maps to a control and a test planned in Phase 9. Refs: [V0 §13] [RM §13.3]

**0.7 Architecture diagram and ADRs** `[C+H]` `RESEARCH`
Do: draw logical + deployment diagrams (Mermaid). Write ADRs: 001 Postgres+pgvector · 002 lexical strategy · 003 queue/worker · 004 parser/OCR strategy · 005 tenancy model & RLS · 006 auth approach · 007 **hosting profile (Compose vs managed Postgres such as Supabase; check pgvector support, RLS, pooling behaviour with transaction-local settings, storage, licence/cost)** · 008 LLM serving profile. Out: `docs/ARCHITECTURE.md`, `docs/adr/ADR-001…008.md`. Verify: each ADR has context, options, decision, evidence, consequences, revisit-trigger. Refs: [V0 §3] [RM §4–5]

**0.8 Phase 0 report and gate** `[C+H]`
**Gate 0:** the existing chatbot is reviewed and its reusable ideas identified (audit); no core DB/model decision made without evidence; seed eval set exists; owner approves ADRs.

---

### Phase 1 — Platform foundation, identity and tenancy

**1.1 Repository scaffold and tooling** `[C]`
Do: create the merged structure (§8, adapted by D-026); pinned Python runtime + lockfile; `ruff`, `mypy`, `pytest`, pre-commit; typed settings (`pydantic-settings`) with validation; `.env.example` (names only). Out: runnable `python scripts/tasks.py check` (`make` is optional; D-026). Verify: CI-equivalent commands pass locally. Refs: [V0 §20–21] [RM §16]

**1.2 Dev stack with Docker Compose** `[C+H]` `RUN-LOCALLY`
Do: PostgreSQL 18 + pgvector 0.8.7 and Valkey 9.2.2 with pinned images, healthchecks, volumes and localhost-only ports (no object-storage service: D-028; no MinIO). Out: `infra/docker-compose.yml`, task-runner commands (`env-init`, `up`, `stack-check`, `down`, `reset`), `docs/DEVELOPMENT.md`. Verify: `docker compose up` → all services healthy; owner confirms. Refs: [RM §5.1]

**1.3 Database layer and first migrations** `[C]`
Do: SQLAlchemy 2 + Alembic; tables: tenant, user, membership, document, document_revision, ingestion_job, audit_event (others arrive with their phase). Out: migrations + models. Verify: upgrade/downgrade cycle passes in test DB. Refs: [V0 §5]

**1.4 Authentication adapter and tenant resolution** `[C]` `RESEARCH`
Do: auth behind an interface (dev-local + OIDC/JWT adapter per ADR-006); server-side tenant/membership resolution; client `tenant_id` is never trusted. Out: middleware + tests. Verify: forged tenant header/body cannot change tenant scope. Refs: [V0 §4.1]

**1.5 RBAC and ACL interfaces** `[C]`
Do: roles `platform_admin`, `tenant_owner`, `tenant_admin`, `knowledge_editor`, `end_user`; document/group ACL model and filter builder. Verify: unit tests for every role × action. Refs: [V0 §4.2]

**1.6 Row-Level Security** `[C]`
Do: non-superuser, non-owner runtime role; `ENABLE` + `FORCE` RLS; `USING` and `WITH CHECK`; tenant context via transaction-local setting; privileges for `TRUNCATE`/`BYPASSRLS` restricted. Verify: SELECT/INSERT/UPDATE/DELETE cross-tenant attempts fail; pooled connections never leak tenant context. Refs: [V0 §4.3]

**1.7 Tenant-isolation test suite** `[C]`
Do: tests through API, direct runtime-role DB queries, and worker code path (the worker-path test is added in step 1.8 together with the worker skeleton). Out: `tests/security/test_tenant_isolation_*.py` run in CI. Verify: Tenant A can neither read nor mutate Tenant B. Refs: [V0 §4.3, §16.5]

**1.8 Object storage adapter and worker skeleton** `[C]`
Do: `ObjectStore` interface with a filesystem backend (default for dev/tests) with tenant-scoped prefixes (the S3-compatible backend is deferred until first needed and must pass the same contract tests — D-038); Celery app on Valkey; tenant context propagated into jobs; idempotent job base class. Verify: job without tenant context is rejected; cross-tenant object access denied. Refs: [V0 §9.5] [RM §18.2]

**1.9 CI, health endpoints, audit events** `[C]`
Do: CI pipeline (lint, types, unit, integration with service containers); `/health` and `/ready`; audit-event writer. Verify: CI green; audit event recorded for tenant-affecting actions. Refs: [V0 §21]

**1.10 Phase 1 report and gate** `[C+H]`
**Gate 1:** tenant A cannot read/mutate tenant B via API, runtime DB role, or worker path; CI green; backup baseline documented.

---

### Phase 2 — Persian/Dari language engine and evaluation harness

**2.1 `persian_dari` package skeleton and spec versioning** `[C]`
Do: `NormalizerSpec` (versioned, serialisable); outputs: `original`, `retrieval_normalized`, `lexical_tokens`; immutable raw-text contract. Verify: same input + same spec version → byte-identical output. Refs: [V0 §6.1] [RM §6.1]

**2.2 Character and Unicode transforms** `[C]`
Do: NFC; Arabic/Persian Yeh/Kaf; tatweel; diacritics as *optional variants*; bidi controls; whitespace/line-break/hyphenation. Each transform independently switchable + tested. Verify: test matrix from [RM §6.3] "Character variants". Refs: [V0 §6.2]

**2.3 ZWNJ, digits and protected identifiers** `[C]`
Do: ZWNJ variants (`می‌شود`/`میشود`/`می شود`) as extra *search forms* only; Persian/Arabic-Indic/Western digit variants; protect phone numbers, USSD strings, SKUs, dates from alteration. Verify: exact codes round-trip unchanged; equivalent queries match. Refs: [V0 §6.2] [RM §6.2–6.3]

**2.4 Offset mapping normalized ↔ original** `[C]`
Do: span mapping so any normalized hit maps back to source offsets. Verify: round-trip property tests. Refs: [V0 §6.1] [RM §15 Phase 2]

**2.5 Tokenization adapter and Hazm evaluation** `[C]` `RESEARCH` `RUN-LOCALLY`
Do: tokenizer interface; evaluate Hazm vs Parsivar/custom rules on Dari + Iranian Persian examples; **no aggressive stemming or stop-word removal by default**. Out: adapter + decision note in `docs/research/tokenization.md`. Verify: no meaning reversal (negation, exceptions) in tests. Refs: [V0 §6.3] [RM §6.2]

**2.6 Dari locale profile and glossary** `[C+H]`
Do: locale profiles `fa-AF` and `fa-IR` (V1 is Persian/Dari only, D-022); the profile mechanism must let other languages (e.g. `ps`, `en`, `ar`) be added later by configuration; per-tenant glossary/alias schema (e.g. موتر/خودرو, شفاخانه/بیمارستان, پوهنتون/دانشگاه — seed only); alias expansion for retrieval; answer-language control (accept Persian and Dari questions; answer in Dari when possible, else Persian — owner requirement). **An empty glossary is valid** (D-016). Out: glossary schema + seed file. Verify: platform works with an empty glossary; expansion is configurable per tenant; owner reads the seed. Refs: [V0 §6.4]

**2.7 Mixed-script handling and language detection** `[C]`
Do: Persian+English+Arabic quotes, URLs, emails, formulas; language detection/explicit profile. Verify: Arabic quotation preserved verbatim in evidence text. Refs: [V0 §6.5]

**2.8 Evaluation harness** `[C]`
Do: JSONL dataset schema; loader; retrieval metrics (Recall@K, Precision@K, MRR@10, nDCG@10, exact-identifier recall); per-split reporting (`fa-AF` vs `fa-IR`, category); experiment tracking to `evals/reports/`. Verify: harness scores a trivial baseline on the seed set reproducibly. Refs: [V0 §16.2] [RM §14.2]

**2.9 Phase 2 report and gate** `[C+H]`
**Gate 2:** original text never modified; normalization deterministic + versioned; tests show no meaning reversal; harness can score candidate models on fixed queries.

---

### Phase 3 — Document ingestion, parsing, OCR and quality control

**3.1 Canonical `DocumentArtifact` schema** `[C]`
Do: Pydantic schema + JSON export: nodes (type, original/normalized text, page, heading path, parent, bbox, table/row/column info, offsets), warnings, versions. Verify: schema round-trip tests. Refs: [RM §7.4] [V0 §5, §7.3]

**3.2 Upload API, validation and quarantine** `[C]`
Do: extension + MIME + magic bytes; size/page limits; zip-bomb/macro/encrypted-file handling; SHA-256; dedup by hash; original bytes to object storage; malware scan hook. Verify: malformed/unsupported/oversized files end `quarantined`/`failed` with a precise report. Refs: [V0 §7.2] [RM §7.2]

**3.3 Ingestion job state machine and worker** `[C]`
Do: implement §4.1 states; idempotent, retryable jobs; dead-letter/failed visibility; trace IDs. Verify: killing a worker mid-job and retrying yields one consistent result. Refs: [V0 §9.5] [RM §7.2]

**3.4 TXT parser** `[C]`
Do: encoding detection, structure heuristics, Persian line-break artifacts. Verify: fixture suite. Refs: [V0 §7.1]

**3.5 DOCX parser** `[C]` `RESEARCH`
Do: headings, paragraphs, lists, tables (merged cells), headers/footers, footnotes via python-docx/Docling adapter. Verify: fixtures with nested headings and complex tables extract with zero dropped elements (counted). Refs: [RM §7.3]

**3.6 Digital PDF parser** `[C]` `RESEARCH`
Do: PyMuPDF blocks/words with coordinates; reading-order repair; RTL columns and tables; page provenance. **Licence flag (D-024):** PyMuPDF is AGPL-3.0 — benchmark it, but also test pypdfium2, pdfminer.six/pdfplumber and Docling and prefer a permissive default. **Known problem (L-001):** the synthetic PDFs' text layers contain swapped lam-alef («کاال»), displaced hamza and glued digits — compare several extractors on `evals/corpus_synthetic/shop/PDF/` and design detection/repair or OCR/review routing. Verify: multi-column + RTL table fixtures; page coverage = pages in file; lam-alef/garbling cases detected by the quality gate. Refs: [RM §7.3]

**3.7 Scan detection, OCR route and page images** `[C]` `RESEARCH`
Do: per-page text-density detection; OCR adapter (PaddleOCR PP-OCRv5 Arabic/Persian candidate; Docling OCR orchestration option); store page images + confidence. Verify: scanned fixture routed to OCR, digital pages not. Refs: [V0 §7.5] [RM §7.3]

**3.8 Parser/OCR benchmark on real files** `[C+H]` `NEEDS-HUMAN-DATA` `RUN-LOCALLY`
Do: owner supplies real documents; agent writes benchmark script; compare character error rate, table-cell accuracy, reading order, latency, licence. Out: `docs/research/parser-ocr-benchmark.md`, ADR-004 updated. Verify: decision backed by numbers. Refs: [V0 §7.5]

**3.9 Quality gate** `[C]`
Do: metrics — page coverage, empty/low-text pages, garbling patterns, reading-order anomalies, table row/col counts, truncation, OCR confidence → `review_required`/`failed`/`parsed`. Verify: deliberately corrupted fixtures never reach `active`. Refs: [V0 §7.4]

**3.10 Review data model and preview API** `[C]`
Do: endpoints exposing original file, extracted text/tables, warnings, page images for admin review (UI comes in Phase 8). Verify: reviewer can approve/reject via API; decisions audited. Refs: [V0 §7.4, §9.2]

**3.11 Parser regression fixtures** `[C+H]` `NEEDS-HUMAN-DATA`
Do: anonymised real-style fixtures: multi-column PDFs, RTL tables, scans, nested headings, mixed Persian/English. Verify: fixtures run in CI. Refs: [RM §15 Phase 3]

**3.12 Phase 3 report and gate** `[C+H]`
**Gate 3:** every required file is processed to approved quality **or** explicitly `failed`/`review_required`/`quarantined`; no failed or suspicious parse becomes active.

---

### Phase 4 — Chunking, embeddings and index construction

**4.1 Chunk schema and metadata contract** `[C]`
Do: tables `chunk`, `embedding_index`, `lexical_index` (+ migration) with all required metadata (tenant, document, revision, parent, heading path, page, element type, offsets/bbox, language, ACL, versions). Verify: no chunk can be inserted without tenant + revision + provenance. Refs: [V0 §8.3] [RM §9.2]

**4.2 Structure-aware parent-child chunker** `[C]`
Do: rules per [RM §9.1] — headings carried, paragraphs kept whole (sentence-boundary splits only when too long), table chunks repeat headers/units/footnotes, lists/procedures keep steps with conditions, parent links, configurable token budget/overlap. Verify: tests for table-header repetition, procedure integrity, parent expansion. Refs: [V0 §8.1–8.2]

**4.3 Duplicate handling** `[C]`
Do: document hash, optional content fingerprint (review, never auto-merge), chunk duplicate linking without losing distinct citations. Refs: [V0 §8.4]

**4.4 Embedding provider interface and model registry** `[C]` `RESEARCH`
Do: provider interface; registry recording model id, pinned revision/hash, dimension, tokenizer, instruction template (query/document prefixes), licence. Verify: query path cannot use a different model than the index generation. Refs: [V0 §10.2] [RM §10]

**4.5 Lexical index** `[C]`
Do: Postgres FTS on the Persian-normalized token field (simple config; no English stemming/stop-words) + exact-identifier fields. Verify: exact codes, dates, names, USSD found; ZWNJ/Yeh-Kaf variants matched. Refs: [V0 §3.3 caveat] [RM §5.1]

**4.6 pgvector tables, HNSW and index generations** `[C]`
Do: versioned index generations, atomic activation switch, rollback command; tenant/ACL filters applied with ANN; exact search as recall baseline. Verify: switching generation is atomic; rollback restores previous results. Refs: [V0 §8.5, §10.2] [RM §9.3]

**4.7 Embedding benchmark** `[C+H]` `RUN-LOCALLY` `RESEARCH`
Do: agent writes reproducible benchmark script; owner runs on GPU/Colab; same corpus, chunks, queries, metrics for every Appendix A embedding candidate (≥ 150-case set, §4.3). Record Recall@K, MRR@10, nDCG@10, exact-ID recall, cross-lingual, latency, VRAM/RAM, index size, licence. Out: `evals/reports/embedding-benchmark-*.md`, ADR "embedding default". Verify: decision + runner-up recorded with numbers; Dari scored separately. Refs: [V0 §10.1] [RM §10.1]

**4.8 Chunking ablation** `[C+H]` `RUN-LOCALLY`
Do: chunk size, overlap (0 % vs 10–15 %), table representation on the chosen embedding. Out: report + defaults. Refs: [V0 §16.3]

**4.9 Re-index, consistency check, rollback commands** `[C]`
Do: CLI to rebuild from immutable originals; consistency checker (chunks ↔ vectors ↔ lexical rows ↔ revisions). Verify: induced drift is detected and repaired. Refs: [V0 §9.5]

**4.10 Phase 4 report and gate** `[C+H]`
**Gate 4:** benchmark compares models/chunkers on identical data; every chunk traces to the correct document revision and location; no mixed embedding spaces.

---

### Phase 5 — Query understanding, hybrid retrieval and reranking

**5.1 Query adapter and `QueryPlan`** `[C]`
Do: reuse normalization spec; keep the **original query verbatim** plus derived forms; `QueryPlan` object (type, locale, subquestions, filters). Refs: [V0 §11.1] [RM §11.1]

**5.2 Query classification and ambiguity** `[C]`
Do: classes — FAQ/fact, exact-identifier, multi-part, comparison, multi-hop, ambiguous, out-of-scope, live-data/action, unsafe. Start rule-based; add an LLM classifier only if measured gain. Verify: labelled-set accuracy reported. Refs: [V0 §11.1]

**5.3 Conditional decomposition** `[C]`
Do: split only genuinely independent sub-questions; keep parent request and dependencies; per-subquestion retrieval; coverage tracking. Verify: single interdependent questions are not fragmented. Refs: [V0 §11.2] [ID]

**5.4 Conversation-aware reference resolution** `[C]`
Do: conversation/message tables + migration; bounded relevant history; resolves "that policy"-style references; history never overrides evidence. Verify: unrelated old turns do not contaminate retrieval. Refs: [V0 §14]

**5.5 Exact-identifier retrieval** `[C]`
Do: lookup channel for codes, names, numbers, dates, USSD, policy IDs. Verify: exact-ID recall measured. Refs: [V0 §11.3]

**5.6 Dense and lexical retrievers with mandatory filters** `[C]`
Do: both channels filter by tenant, ACL, active revision, effective date, language **before** ranking. Verify: negative tests — unauthorised, deleted, superseded chunks never appear in candidates. Refs: [V0 §4.3, §11.3]

**5.7 Fusion (RRF) and alternatives** `[C+H]` `RUN-LOCALLY`
Do: RRF baseline; compare alternatives (e.g. DBSF) only on the labelled set. Refs: [V0 §11.3]

**5.8 Parent/sibling expansion, dedup, context packing** `[C]`
Do: expand child → parent when needed; dedupe; token-budgeted packing with source diversity. Refs: [V0 §8.2] [RM §11.1 steps 9–11]

**5.9 Reranker adapter and benchmark** `[C+H]` `RESEARCH` `RUN-LOCALLY`
Do: adapter behind interface (can be disabled); compare Appendix A rerankers on labelled pairs; measure NDCG/MRR gain vs latency/cost. Verify: kept only if gain justifies cost. Refs: [V0 §10.4] [RM §10.2]

**5.10 Evidence gate and calibration** `[C+H]`
Do: signals — dense/lexical ranks, reranker score, exact match, subquestion coverage, source status/date, independent support, conflicts; calibrate thresholds on answerable vs unanswerable Dari/Persian cases; output per §4.2. Verify: calibration report; false-abstention and false-answer rates. Refs: [V0 §11.5] [RM §11.3]

**5.11 Ablations and failure analysis** `[C+H]` `RUN-LOCALLY`
Do: dense-only vs lexical-only vs hybrid; ±reranker; ±parent-child; original vs rewrite/decomposition; top-K variants. Publish table + error analysis by language/category. Refs: [V0 §16.3]

**5.12 Phase 5 report and gate** `[C+H]`
**Gate 5:** retrieval metrics and per-category failures published; unauthorised chunks cannot enter candidates; each advanced method retained only with measured gain.

---

### Phase 6 — Grounded generation, citations and abstention

**6.1 LLM provider adapter** `[C]` `RESEARCH`
Do: provider-neutral interface (hosted API and local OpenAI-compatible servers), streaming, timeouts, retries, token accounting; pinned model/revision/params in registry. Refs: [RM §5.1] [V0 §3.3]

**6.2 Prompt registry and answer schema** `[C]`
Do: versioned prompts (assistant role, rewrite/decompose, answer, claim check, history summary, optional tool routing); `RAGResponse` schema (§4.2); prompt version stored in every trace. Refs: [V0 §13.1, §12]

**6.3 Context builder** `[C]`
Do: evidence delimited as data with application-issued source IDs; token budget; source metadata. Refs: [V0 §13.2] [RM §12.2]

**6.4 Answer policies per evidence outcome** `[C]`
Do: behaviour table §4.2; answer language/register follows tenant/user locale (Dari not silently converted to Iranian Persian); نیم‌فاصله conventions; domain terms preserved. Refs: [V0 §12.1–12.2]

**6.5 Citations: structured output, resolver, ACL re-check** `[C]`
Do: model cites only IDs from context; server resolves to revision/page/section/excerpt and re-checks tenant/ACL. Verify: fabricated IDs rejected. Refs: [V0 §12.3] [RM §12.3]

**6.6 Answer validators and bounded repair** `[C]`
Do: schema check; citation IDs ∈ retrieved set; quotes are exact source substrings; subquestion coverage; unsupported-claim detection; one bounded repair attempt, otherwise abstain. Refs: [V0 §12.4]

**6.7 Compound-answer synthesis** `[C]`
Do: one coherent answer to the parent message; label unanswered parts. Refs: [V0 §11.2]

**6.8 Generation model benchmark** `[C+H]` `RESEARCH` `RUN-LOCALLY` `NEEDS-HUMAN-DATA`
Do: compare Appendix A LLM candidates on grounded answers, citation accuracy, **Dari fluency (native review)**, latency, licence, GPU/API cost. Out: report + ADR-008 final. Refs: [RM §10.2]

**6.9 Red-team and regression set** `[C+H]`
Do: injection in user text/documents/OCR, unsupported-answer, secret-leak, out-of-scope cases; run in CI (deterministic subset). Refs: [V0 §13.3, §16.5]

**6.10 Minimal end-to-end API/CLI** `[C]`
Do: `POST /v1/chat` + CLI wrapper over the real pipeline (no mocks). Verify: **M1 demo** — upload sample docs → ask → cited/abstained answers. Refs: [V0 §15.3]

**6.11 Phase 6 report and gate** `[C+H]`
**Gate 6 = Milestone M1:** reviewed answers cite only actual retrieved evidence; unsupported/conflicting/out-of-scope cases behave correctly; zero fake citations.

---

### Phase 7 — Admin operations and document lifecycle

**7.1 Admin API** `[C]`
Do: upload, list, status, preview, approve, edit/replace, rollback, delete — tenant-scoped, audited. Refs: [V0 §9]

**7.2 Revision lifecycle and atomic activation** `[C]`
Do: new immutable revision per edit; stage → validate → atomic `active_revision_id` switch; old revision kept per retention; row-level lock against racing activations. Verify: failed new revision leaves the old one retrievable. Refs: [V0 §9.3, §9.5]

**7.3 Cascading delete, ACL revocation, cache invalidation** `[C]`
Do: immediate retrieval revocation; remove vectors, lexical rows, summaries, cached answers; apply retention/legal-hold to originals/audit. Verify: deleted/revoked content cannot be retrieved or cited. Refs: [V0 §9.4]

**7.4 Folder sync adapter** `[C]`
Do: manifest + hash reconciliation for the §4.6 folder layout; scheduled scan (events can be missed); tenant bound by trusted config. Refs: [RM §8.1] [V0 §1.4]

**7.5 Reconciler and repair command** `[C]`
Do: detect missed adds/edits/deletes, orphan chunks/vectors/lexical rows/cache keys; repair. Verify: induced orphan is found and fixed. Refs: [V0 §9.5] [RM §8.3]

**7.6 Failure-mode tests** `[C]`
Do: simultaneous edits, failed parse, failed indexing, rollback, worker crash. Refs: [V0 §9.5]

**7.7 Phase 7 report and gate** `[C+H]`
**Gate 7:** add/edit/delete/rollback work end-to-end; no stale deleted/superseded chunk retrievable; activation is atomic.

---

### Phase 8 — Chat UI, public API and integrations

**8.1 Web scaffold with RTL foundations** `[C+H]` `RESEARCH`
Do: Next.js + TypeScript; RTL from the layout; Persian typography; bidi-safe mixed text. The hosting target (e.g. Vercel) follows ADR-007; any Vercel/Supabase action the owner must do is written as numbered simple-Dari steps in `docs/HUMAN_TASKS.md`. Refs: [V0 §15.1]

**8.2 Chat UI** `[C]`
Do: streaming, history, new chat, loading/retry/error, copy, feedback with categories, explicit partial/insufficient/conflicting/stale states. Refs: [V0 §15.1]

**8.3 Citation cards and source viewer** `[C]`
Do: source chip (title, page, section, revision/date), expandable exact excerpt, authorised preview link. Verify: every displayed source opens and is authorised. Refs: [RM §12.3]

**8.4 Admin UI** `[C]`
Do: upload/folder connection, status, extraction preview and warnings, review/approval queue, revision history, rollback, delete with clear retention text, failed-job retry. Refs: [V0 §15.2]

**8.5 Tenant administration** `[C]`
Do: users/roles/groups invitations, glossary editor, language profile, settings, usage/quota view. Refs: [V0 §15.2]

**8.6 Public API v1** `[C]`
Do: versioned REST + OpenAPI, tenant-scoped API keys/OAuth per ADR-006, CORS allowlist, rate limits, stable citation schema, ingestion webhooks. Refs: [V0 §15.3]

**8.7 Embeddable widget** `[C]`
Do: widget + integration sample; public widget identity ≠ authorisation for private data. Refs: [RM §3.1]

**8.8 Business connector contract** `[C+H]`
Do: define interface (per-tenant config, least privilege, schema validation, idempotency, confirmation for consequential actions, audit). Implement **one read-only reference connector only if the pilot needs it**. Refs: [V0 §13.4] [RM §3.2]

**8.9 Phase 8 report and gate** `[C+H]`
**Gate 8 = Milestone M2:** Persian/Dari users work end-to-end; every displayed source is traceable and authorised; live actions are not conflated with static RAG.

---

### Phase 9 — Security, Persian QA, load and production hardening

**9.1 Security suite** `[C]`
Do: cross-tenant, cross-user, ACL, deleted-source, cache-isolation, secret-redaction, malicious-file, citation-tampering, unauthorised-tool tests. Refs: [V0 §16.5] [RM §13.3]

**9.2 Prompt-injection and poisoned-document tests** `[C]`
Do: direct/indirect injection, hidden text, OCR injection; suspicious-content quarantine/warning. Refs: [V0 §13.3]

**9.3 Persian/Dari QA and full evaluation** `[C+H]` `NEEDS-HUMAN-DATA`
Do: expand to 300–500 cases (§4.3); native-speaker review; full benchmark + ablations; Dari and Persian scores reported separately. Refs: [V0 §16] [RM §14]

**9.4 Observability** `[C]`
Do: OpenTelemetry-compatible traces (Phoenix or Langfuse candidates), stage timings, versions, scores, token/cost; redacted logs; dashboards and alerts (error rate, queue backlog, model saturation, index drift, ingestion failures, tenant-boundary violations). Refs: [V0 §17] [RM §18.2]

**9.5 Load and capacity tests** `[C+H]` `RUN-LOCALLY`
Do: k6/Locust; baseline **100 concurrent active sessions** with in-flight generations measured separately; p50/p95/p99, TTFT, queue wait, CPU/RAM/GPU, cost per answer; tune HNSW, batching, caches, rate limits, worker concurrency. Refs: [V0 §17, §19.6] [RM §18.3]

**9.6 Backup/restore and rollback drills** `[C+H]`
Do: demonstrate DB/object-store restore, index rebuild, deployment rollback. Refs: [V0 §16.4]

**9.7 SLOs, security report, runbooks** `[C]`
Out: `docs/runbooks/`, SLO doc, security report, load/cost report. Refs: [V0 §21]

**9.8 Phase 9 report and gate** `[C+H]`
**Gate 9:** all security tests pass; targets in V0 §16.4 / RM §14.3 met on actual hardware (thresholds are provisional until ratified with the pilot customer); no open tenant-isolation or stale-data defect.

---

### Phase 10 — Pilot, release and repeatable onboarding

**10.1 Pilot tenant setup and real-document ingestion** `[C+H]` `NEEDS-HUMAN-DATA`
**10.2 Native validation of terminology and answers** `[H]`
**10.3 Feedback loop → gold-set update; fix parser/retrieval before prompt tuning** `[C+H]`
**10.4 Final licence/SBOM/model registry and legal review flags** `[C+H]` `RESEARCH` — Refs: [V0 §10.3, §19.4]
**10.5 Onboarding runbook and tenant configuration template** `[C]` — Refs: [V0 §19.1]
**10.6 Quotas, metering, support/SLA model (business decisions)** `[H]` — Refs: [V0 §19.5]
**10.7 Deployment guide, release notes, known-limitations register, handover package** `[C]` — Refs: [V0 §21]
**10.8 Phase 10 report and gate** `[C+H]`
**Gate 10 = Milestone M3:** a new customer is onboarded by tenant configuration + authorised integration + content import — **not** by rewriting core RAG code; quality, security, capacity, licensing and operations are documented. Then verify the Definition of Done ([V0 §23]).

---

## 6. Cross-cutting checklist (apply in every step)

- **Security:** tenant/ACL respected? new endpoint authorised server-side? no secrets in code/logs? untrusted input handled as data?
- **Evaluation:** does this change affect retrieval/answers? run the regression subset; record deltas.
- **Observability:** trace/log with versions and IDs, without raw private content.
- **Licensing:** any new model/library → add to the registry with licence (Appendix A / `docs/research/`).
- **Documentation:** update `PROGRESS.md`, relevant ADR/doc, and write the step report.
- **Tests:** unit + (where relevant) integration/security/Persian tests actually executed; report exact commands and results.

---

## 7. Phase report template and Definition of Done

Use the template in `docs/WORKFLOW.md` §6 (derived from [V0 §22] and [RM §20]). The Definition of Done is [V0 §23] verbatim — do not weaken it. **Final principle:** build an evidence-grounded Persian/Dari information-retrieval platform, not merely an LLM chatbot connected to a vector database.

---

## 8. Repository structure (merged from V0 §20 and RM §16)

```text
repo/
  README.md  AGENTS.md  CLAUDE.md  IMPLEMENTATION_PLAN.md  PROGRESS.md  DECISIONS.md
  ARCHITECTURE.md -> docs/ARCHITECTURE.md      SECURITY.md      .env.example     .gitignore
  pyproject.toml  <lockfile>  alembic.ini  Makefile
  infra/            # docker-compose, Dockerfiles, backup/deploy manifests
  configs/          # defaults, tenant profiles, model configs, thresholds
  migrations/
  apps/
    api/            # FastAPI: routes, dependencies, middleware, schemas
    worker/         # Celery tasks, scheduled reconciliation
    web/            # Next.js chat + admin UI
  packages/
    core/  tenancy/  persian_dari/  ingestion/ (validators, parsers, ocr, quality, storage)
    chunking/  indexing/ (embeddings, lexical, vector, generations)
    retrieval/ (query_understanding, decomposition, fusion, reranking, evidence_gate)
    generation/ (prompts, providers, citations, validators)
    conversations/  integrations/business_apis/  evaluation/  observability/
  tests/            # unit, integration, security, e2e, fixtures
  evals/            # datasets, corpus_synthetic, reports
  docs/             # adr, audit, research, security, runbooks, deployment, api, reference, templates
  scripts/          # ingest, reindex, reconcile, benchmark
  knowledge_sources/ (gitignored; real documents are never committed)
  .claude/          # skills, commands, settings (stage-2 kit)
```
Adapt to the existing repo conventions after Phase 0; do not force a rewrite. Package name for the language engine: `persian_dari`.

---

## Appendix A — Candidate registry (verification status)

Initial values come from the reference documents (dated 2026-12-07). **Updated 2026-12-10 by step 0.5** — details, sources and confidence in `docs/research/candidates-2026-12.md`. `PARTIAL` = some facts verified, the rest due at the named step. Re-verify before use (4.4, 5.9, 6.1, 10.4).

| Role | Candidate | Notes | Status |
|---|---|---|---|
| Embedding | Qwen3-Embedding 0.6B / 4B / 8B | Apache-2.0 confirmed; 0.6B realistic for laptop/Colab | VERIFIED licence |
| Embedding | F2LLM-v2 (80M–14B) | Paper March 2026; Persian on its chart; per-size licence due at 4.4 | PARTIAL |
| Embedding | Hakim (Persian) | Persian-specific, FaMTEB/RAG focus; trained on Iranian Persian; licence due at 4.4 | PARTIAL (**new**) |
| Embedding | Tooka-SBERT-V2 Large/Small (PartAI) | Persian-specific; licence due at 4.4 | PARTIAL (**new**) |
| Embedding | Octen-Embedding (Qwen3-based fine-tune) | Apache-2.0 per card; Persian unproven | PARTIAL (**new**, optional) |
| Embedding | `intfloat/multilingual-e5-large-instruct` | Needs exact instruction/prefix format; card due at 4.4 | UNVERIFIED |
| Embedding | `BAAI/bge-m3` | MIT confirmed; dense+sparse+multi-vector | VERIFIED licence |
| Embedding | `google/embeddinggemma-300m` | **Gemma Terms of Use** (gated); 2K ctx; no float16. [RM R19] links `h2oai/…` — use the official Google card | VERIFIED terms |
| Embedding | Jina embeddings v5 text-small | CC-BY-NC-4.0 per references → **not a commercial default** | UNVERIFIED |
| Embedding | Cloud embedding API (e.g. Gemini) | Free quota: data used for improvement → synthetic data only (D-025) | FLAG |
| Reranker | Qwen3-Reranker 0.6B / 4B / 8B | Apache-2.0 confirmed | VERIFIED licence |
| Reranker | bge-reranker-v2-m3 | base/large are MIT; v2-m3 card due at 5.9 | UNVERIFIED |
| LLM | Qwen3 Instruct family (+ newer generations) | Licence, sizes, Dari quality due at 6.1/6.8 | UNVERIFIED |
| LLM API | Gemini (free/unpaid) | Content used for improvement + human review; no private data (D-025) | FLAG |
| LLM API | Groq (free) | No training, ≤30-day logs, ZDR available; tiny token limits (check live page) | VERIFIED terms |
| LLM API | Hugging Face inference | Not checked | UNVERIFIED |
| Persian NLP | Hazm (+ Parsivar/custom comparison) | Wrap behind interface; licence/maintenance due at 2.5 | VERIFIED 2026-12-30, not adopted: own rules are the default (D-044, `docs/research/tokenization.md`) |
| PDF | PyMuPDF | **AGPL-3.0** (commercial licence available) → benchmark only, not a default (D-024) | FLAG |
| PDF | pypdfium2 | Apache-2.0 / BSD-3 | VERIFIED licence (**new**) |
| PDF | pdfminer.six / pdfplumber | MIT | VERIFIED licence (**new**) |
| DOCX/structure | python-docx, Docling | Docling MIT per directory; Persian/RTL tables untested | PARTIAL |
| OCR | PaddleOCR PP-OCRv5 / PaddleOCR-VL / PP-OCRv6 | Persian support unproven (sources conflict); benchmark on own scans | UNVERIFIED |
| Vector | pgvector (HNSW/IVFFlat) | V1 baseline. **Pinned 0.8.7** (Oct 2026): 1.0.0 was released 2026-12-08 with changed defaults (iterative HNSW scans on, new IVFFlat probes) — adopt only after our own test. Qdrant only if measured need | VERIFIED version (2026-12-12) |
| Database | PostgreSQL 18 (18.7); 19.0 just released | Image `pgvector/pgvector:0.8.7-pg18`; first `docker compose pull` confirms the tag | PARTIAL |
| Auth | PyJWT 2.15.1 (MIT) · cryptography 51.0.1 (Apache-2.0 OR BSD-3) | JWT verification; licences read from package metadata 2026-12-14 | VERIFIED licence |
| API | FastAPI 0.168.0 (MIT) · Starlette 1.10.0 (BSD-3) | Verified by the tests of steps 1.4-1.7 | VERIFIED licence |
| Queue | Celery 5.7.0 (BSD-3) · kombu 5.7.0 · redis-py 8.2.1 (MIT) | Tested against Redis 7.0 in the sandbox; Valkey run by the owner pending | PARTIAL |
| Server | uvicorn 0.58.0 (BSD-3) | Smoke-tested (`/health`, `/ready`) | VERIFIED licence |
| Telemetry | opentelemetry-api 1.46.1 | Hard dependency of FastAPI 0.168; wanted anyway for step 9.4 | VERIFIED |
| CI | GitHub Actions: checkout v7.0.1, setup-python v7.1.0 (pinned by hash) | Workflow not yet run on GitHub | UNVERIFIED |
| HTTP | httpx2 2.18.1 (BSD-3, fork of httpx 0.28.1 by Pydantic) | Required by Starlette ≥ 1.0 TestClient; replaces httpx (D-036) | VERIFIED licence |
| Queue/cache | Valkey 9.2.2 (BSD-3-Clause) | Redis ≥ 8 is RSALv2/SSPLv1/AGPLv3; ≤ 7.2 BSD; Valkey is a protocol-compatible fork (D-029). Celery compatibility is proven in step 1.8 | VERIFIED licence |
| Queue/cache | Redis 8+ | Tri-licensed incl. AGPLv3 → avoid as a default | FLAG |
| Object storage | MinIO Community Edition | AGPLv3, **maintenance mode, no official images/binaries since Oct 2025, repo archived Apr 2026** → not a base for new systems (D-028) | FLAG |
| Object storage | SeaweedFS | Apache-2.0, Go, single node possible; S3 parity must be tested | PARTIAL |
| Object storage | RustFS | Apache-2.0, Rust; still alpha/RC per sources | UNVERIFIED |
| Object storage | Garage | AGPLv3, built for ≥3 nodes; single node needs a layout step | PARTIAL |
| Hosting | Supabase Free / Pro | Free: 500 MB, paused after 1 week, no backups; Pro from $25/mo (see research note) | VERIFIED limits |
| Observability | OpenTelemetry; Phoenix or Langfuse | — | UNVERIFIED |
| Evaluation | Ragas (diagnostic only) | Human review remains authority | UNVERIFIED |
| Serving | Ollama/llama.cpp (dev), vLLM/SGLang (GPU) | After LLM benchmark | UNVERIFIED |
| Load | k6 / Locust | — | UNVERIFIED |

## Appendix B — Source map (find details fast)

| Topic | V0 | RM |
|---|---|---|
| Correctness boundary, modes | §1 | §3 |
| Multi-tenancy, RLS, roles | §4 | §13.2 |
| Data model | §5 | §17 |
| Persian/Dari engine | §6 | §6 |
| Ingestion, quality, OCR | §7 | §7 |
| Chunking, metadata, dedup | §8 | §9 |
| Lifecycle (add/edit/delete) | §9 | §8 |
| Models and governance | §10 | §10 |
| Query + retrieval | §11 | §11 |
| Generation, citations | §12 | §12 |
| Prompts, injection, security | §13 | §13.3 |
| Conversation memory | §14 | §13.1 |
| UI / API surface | §15 | §15 Phase 8 |
| Evaluation, thresholds | §16 | §14 |
| Observability, capacity | §17 | §18 |
| Commercial readiness | §19 | §19 |
| Agent contract | §0, §22 | §20 |
| Risks | §2.4 | §21 |
| Original idea | — | `01_idea.extracted.md` |

> Note: the cross-reference table in V0 §2.1 uses some stale section numbers (e.g. cleaning is §6, human review is §7.4). Navigate by heading names.
