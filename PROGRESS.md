# PROGRESS.md — Living project state (the agent's working memory)

> Update at the end of every session. Keep it short and factual. Never put secrets here.

## Current state

- **Current phase:** 0A — Bootstrap
- **Current step:** 0A.1 — Create the GitHub repository and commit the stage-1 files `[H]`
- **Last completed step:** (none)
- **Last updated:** 2026-12-09 · by: planning session (stage 1)
- **Milestone:** none reached yet (M1 after Phase 6, M2 after Phase 8, M3 after Phase 10)

## Blockers / waiting on the owner

- 0A.1: owner creates the repo and uploads the stage-1 files (see `docs/HUMAN_TASKS.md`).
- 0A.2: owner answers the project-profile questions (`docs/HUMAN_TASKS.md` §4).

## Open questions (decide early; each needs an answer or an explicit assumption)

| # | Question | Needed by | Answer / assumption |
|---|---|---|---|
| Q1 | Available hardware for dev and pilot (GPU? RAM? OS?) | 0A.2 | — |
| Q2 | LLM approach for dev/pilot: hosted API vs self-hosted; monthly budget | 0A.2 / ADR-008 | — |
| Q3 | Hosting profile for dev/pilot: Docker Compose on own machine/server vs managed Postgres (e.g. Supabase) | ADR-007 | — |
| Q4 | First pilot tenant/domain (shop? telecom? organisation?) and expected users | 0A.2 | — |
| Q5 | Do real sample documents exist (5–10, anonymised)? Any scanned PDFs? | 0.4 / 3.8 | — |
| Q6 | Who is the native Dari reviewer for glossary/answers? | 0.4 / 2.6 | — |
| Q7 | Default answer language/profile (Dari `fa-AF` vs Iranian `fa-IR`) | 2.6 | — |

## Stage status of the planning kit

- [x] Stage 1 — plan, agent rules, progress, decisions, workflow, human guide, frozen references
- [x] Stage 2 — skills, slash-commands, settings, templates (ADR/report/eval/glossary/profile), `.env.example`, skeleton folders (created 2026-12-09; pyproject/CI/Docker are built in Phase 1 after research)
- [ ] Stage 3 — start execution at Phase 0 (audit of Zeb-Hazaragi)

## Step checklist

Legend: `[ ]` todo · `[~]` in progress · `[x]` done (Verify passed, report written) · `[!]` blocked

**Phase 0A — Bootstrap**
- [ ] 0A.1 Create repo + commit stage-1 files
- [ ] 0A.2 Fill Project Profile
- [ ] 0A.3 Install stage-2 agent kit (files created; mark done when committed to the repo)
- [ ] 0A.4 Record execution environments

**Phase 0 — Audit, discovery, architecture freeze**
- [ ] 0.1 Audit Zeb-Hazaragi chatbot
- [ ] 0.2 Capture baseline behaviour
- [ ] 0.3 Requirements & assumptions register
- [ ] 0.4 Seed eval set + synthetic corpus
- [ ] 0.5 Freshness research on candidates
- [ ] 0.6 Threat model
- [ ] 0.7 Architecture diagram + ADRs 001–008
- [ ] 0.8 Phase 0 report + Gate 0

**Phase 1 — Platform foundation, identity, tenancy**
- [ ] 1.1 Repo scaffold + tooling
- [ ] 1.2 Dev stack (Docker Compose)
- [ ] 1.3 DB layer + first migrations
- [ ] 1.4 Auth adapter + tenant resolution
- [ ] 1.5 RBAC + ACL interfaces
- [ ] 1.6 Row-Level Security
- [ ] 1.7 Tenant-isolation test suite
- [ ] 1.8 Object storage + worker skeleton
- [ ] 1.9 CI, health endpoints, audit events
- [ ] 1.10 Phase 1 report + Gate 1

**Phase 2 — Persian/Dari language engine + eval harness**
- [ ] 2.1 Package skeleton + spec versioning
- [ ] 2.2 Character/Unicode transforms
- [ ] 2.3 ZWNJ, digits, protected identifiers
- [ ] 2.4 Offset mapping
- [ ] 2.5 Tokenization adapter + Hazm evaluation
- [ ] 2.6 Dari locale profile + glossary
- [ ] 2.7 Mixed-script + language detection
- [ ] 2.8 Evaluation harness
- [ ] 2.9 Phase 2 report + Gate 2

**Phase 3 — Ingestion, parsing, OCR, quality gate**
- [ ] 3.1 Canonical DocumentArtifact schema
- [ ] 3.2 Upload API, validation, quarantine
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

- 2026-12-09 — Stage 2 kit created (6 skills, 7 slash-commands, settings, templates, eval examples, skeleton folders). Single combined package `persian-dari-rag-kit.zip` replaces the stage-1 zip.
- 2026-12-09 — Stage 1 planning kit created (plan v1, AGENTS, DECISIONS, WORKFLOW, HUMAN_TASKS, frozen references).

## Learnings / gotchas (append as discovered)

- (none yet) — longer notes go in `docs/LEARNINGS.md` once it exists.
