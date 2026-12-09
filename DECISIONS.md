# DECISIONS.md — Decisions and deviations from the reference documents

Rule: the reference documents (`docs/reference/`) are the researched baseline. Every deviation, addition or technical change is logged here **with evidence**. See `IMPLEMENTATION_PLAN.md` §0.4 for the change protocol.

Entry format: `D-NNN · date · type · status` — what changed · why · evidence · risk · rollback.
Types: `STRUCTURE` (ordering/organisation only), `RECONCILE` (V0 vs RM difference resolved), `ADDITION` (new item not in references), `TECHNICAL` (changes a technical choice — requires research evidence), `PROCESS`.

---

## A. Plan deltas made when creating Execution Plan v1 (2026-12-09)

No technical choice from the references was removed or replaced. All entries below are structure, reconciliation or additions.

| ID | Type | Change | Why | Evidence / risk |
|---|---|---|---|---|
| D-001 | STRUCTURE | Execution plan v1 uses **V0 as the base** and RM as cross-check; candidates and details missing from V0 were merged in from RM (Qwen3-Embedding-4B, Qwen3-Reranker-0.6B + BGE reranker, Qwen3 LLM sizes, PyMuPDF/python-docx/Docling, Phoenix/Langfuse + OpenTelemetry, vLLM/SGLang/Ollama, k6/Locust, starting retrieval pool sizes, folder layout, release order, `RAGResponse` schema, risk table). | The two documents overlap ~90 %; each held details the other lacked. | Source-only merge; no new claims. |
| D-002 | ADDITION | New **Phase 0A (Bootstrap)** before Phase 0. | Repo, agent files, project profile and execution-environment facts must exist before any audit work; otherwise sessions have no shared state. | Low risk. |
| D-003 | STRUCTURE | Phases split into numbered **steps** (≈ one session each) with Verify lines; **milestones M1/M2/M3** added. | Original phases are too large for session-by-session work; milestones give demonstrable checkpoints. | Phase gates unchanged. |
| D-004 | RECONCILE | **Single document state machine** (plan §4.1) merging V0 §9.1 and RM §8.2. | Two similar but different state lists. | Superset of both; nothing dropped. |
| D-005 | RECONCILE | **Evidence-gate outcomes (7, V0 §11.5) mapped to response `status` values** (plan §4.2); RM's 4-value status extended. | RM's status list could not express conflicting/stale/live-data/denied cases required by V0. | Can be revised in Phase 6 ADR. |
| D-006 | RECONCILE | **Evaluation-set ladder** 30–50 → ≥150 → 300–500 (plan §4.3). | V0 says 150–300 for first benchmark, RM says 30–50 early and 300–500 for pilot. | Consistent with both. |
| D-007 | RECONCILE | **Chunk overlap**: benchmark 0 % and 10–15 %; default chosen by ablation. | V0 says add overlap only if it helps; RM suggests modest overlap as a starting experiment. | Resolved by measurement (step 4.8). |
| D-008 | RECONCILE | **Scanned PDF**: stays in Phase 3 (V0: mandatory V1) but is sequenced after DOCX/TXT/digital PDF (RM: Release 1.1); gate relaxed to "adapter + sample benchmark" if the pilot corpus has no scans. | Resolves V0/RM conflict without dropping OCR. | Low risk. |
| D-009 | RECONCILE | **Folder convention**: RM's `knowledge_sources/tenants/<key>/{inbox,processed,rejected}` adopted for the watched-folder adapter; V0's `DOCX/PDF/TXT` sub-folders kept inside `inbox/`. Upload API remains primary. | RM's layout covers processing/rejection states. | Low risk. |
| D-010 | RECONCILE | **EmbeddingGemma card link**: RM [R19] points to `h2oai/embeddinggemma-300m`; V0 points to `google/embeddinggemma-300m`. Use the official Google card; verify in step 0.5. | Source discrepancy found while reading. | Verify before use. |
| D-011 | PROCESS | All model/leaderboard/licence claims carry a **date (2026-12-07)** and start as `UNVERIFIED` in Appendix A; step 0.5 re-checks them. Today is 2026-12-09 and newer models may exist. | Leaderboards and licences are time-sensitive (both references say so). | Prevents stale choices. |
| D-012 | PROCESS | Agent-facing documents are **English**; owner-facing guide `docs/HUMAN_TASKS.md` is **Dari**. | Agents and code tooling work most reliably in English; the owner works in Dari. | None. |
| D-013 | ADDITION | `docs/reference/` holds a **frozen copy of V0** and **extracted Markdown copies** of the two .docx files. | Agents reading from GitHub cannot parse .docx well; frozen copies keep citations (`[V0 §n]`, `[RM §n]`) stable. | Extraction may slightly reformat tables; originals remain the authority. |
| D-014 | ADDITION | Phase 0 adds **ADR-007 (hosting profile: Compose vs managed Postgres such as Supabase)** and **ADR-008 (LLM serving profile)** as explicit open decisions, marked `RESEARCH`. | References assume "local/on-prem first, cloud-compatible" but leave the dev/pilot hosting profile and LLM serving to the owner's hardware/budget. | No choice made yet. |
| D-015 | NOTE | V0 §2.1's cross-reference table has stale section numbers (e.g. says cleaning = "Section 7", human review = "Section 8.2"). Navigate by heading names; plan Appendix B maps topics to correct sections. | Found while reading. | None. |

## B. Open technical decisions (to be resolved through ADRs)

| ADR | Topic | Planned step | Status |
|---|---|---|---|
| 001 | PostgreSQL + pgvector as V1 store | 0.7 | baseline LOCKED, confirm |
| 002 | Lexical strategy (Postgres FTS vs OpenSearch trigger) | 0.7 | baseline LOCKED, confirm |
| 003 | Queue/worker (Celery vs lighter) | 0.7 | baseline LOCKED, confirm |
| 004 | Parser/OCR strategy | 0.7 → 3.8 | open (benchmark) |
| 005 | Tenancy model and RLS | 0.7 → 1.6 | baseline LOCKED, confirm |
| 006 | Authentication approach | 0.7 → 1.4 | open (RESEARCH) |
| 007 | Dev/pilot hosting profile | 0.7 | open (RESEARCH) |
| 008 | LLM serving profile | 0.7 → 6.8 | open (RESEARCH + benchmark) |
| 009 | Default embedding model | 4.7 | open (benchmark) |
| 010 | Reranker on/off + model | 5.9 | open (benchmark) |
| 011 | Default chunking parameters | 4.8 | open (ablation) |

## C. Decision log (append new decisions below, newest first)

_(none yet)_
