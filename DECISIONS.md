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

### Decisions from the owner's project-profile answers (2026-12-09)

| ID | Type | Decision | Why | Evidence / risk |
|---|---|---|---|---|
| D-016 | PROCESS | Native Dari reviewer and tenant glossary are **not required** by the owner. Glossary stays an optional platform feature (empty glossary valid). Dari quality results are labelled "reviewed by owner only"; step 2.6/0.4/9.3 no longer block on a formal reviewer. | Owner's explicit scope decision. | Risk: Dari quality cannot be independently confirmed; N9 (separate Dari metrics) still applies. Revisit before a real customer. |
| D-017 | PROCESS | First pilot tenant = fictional Afghan online shop «بازار آنلاین نمونه»; a tiny second tenant (e.g. telecom) is added later for isolation tests (needs ≥ 2 tenants). | Owner delegated the choice; shop covers FAQ, tables, exact codes, policies; telecom adds USSD-style exact codes. | None. |
| D-018 | PROCESS | Dev LLM profile hypothesis: free hosted LLM APIs (Hugging Face, Groq, Google AI Studio) behind the provider-neutral adapter; Ollama only for small local experiments (laptop has no GPU). Free tiers are **dev/demo only until research confirms** rate limits, data-use terms and Dari quality. | Owner's hardware: no GPU, 16 GB RAM; Colab free GPU for benchmarks. | Not researched yet → ADR-008 + steps 0.5, 6.8. Do not send private data to free tiers before reading their terms. |
| D-019 | ADDITION | Synthetic corpus (2 DOCX, 2 PDF, 2 TXT) + `FACTS.md` created in `evals/corpus_synthetic/shop/` with deliberate traps (stale FAQ vs newer policy, live-data, exact codes, weight-surcharge arithmetic, mixed digits). PDFs intentionally keep their extraction artifacts (L-001). | Owner asked for 2 samples of each type; ground truth is needed to write the seed eval set. | PDFs are digital-only; scanned samples still missing (step 3.7/3.8). |
| D-020 | PROCESS | Deployment direction: package for **both** cloud and customer-own server (Docker); pilot on a cloud server mirroring production; final hosting profile via ADR-007 with research. | Owner prefers cloud pilot but asked what customers choose; the answer varies (small firms favour cloud/managed; banks, telecoms, government often require own servers). | No data-backed market claim made; decision stays open. |
| D-021 | ADDITION | The old chatbot's ≈45-question eval set (`src/lib/rag/evalSet.ts`, fa/ps/en, ~10 out-of-scope/injection) is converted to the new JSONL schema in step 2.8 and kept as a **regression baseline** next to the new seed set. Only the Persian questions are ported (see D-022). | Preserves what the demo already handles; avoids silent regressions. | Questions are document-id-level, so only retrieval metrics can be ported. |
| D-022 | PROCESS | (1) **V1 language scope = Persian/Dari only** (owner, 2026-12-09); Pashto, English and others may be added later by configuration — the design must not hard-code languages. (2) The Zeb Hazaragi chatbot is **an example only**, not the foundation: the audit is an input, step 0.2 (baseline capture) becomes **optional** and Gate 0 no longer requires regression protection of the old bot. | Explicit owner instruction. | Old Pashto/English eval questions are not ported. If the old bot's behaviour matters later, 0.2 can still be done. |
| D-023 | PROCESS | **Delivery model:** the agent commits directly to `main` of the GitHub repo (one commit per step, descriptive messages) and gives the owner a phase summary with the commit list at each gate; branches/PRs only for risky changes; the owner uploads binary files. Fallback: ZIP per phase. Replaces the earlier branch-per-step + PR-merge rule. | Owner request: avoid repetitive manual uploads and merges. | Direct-to-main has no review gate → mitigated by step Verify lines, gates, small commits, and the owner's ability to revert. The sandbox cannot be relied on as storage between sessions, so GitHub must hold the work. Repo is currently public (owner, 2026-12-10); private repos were not visible to the connector earlier. **Update 2026-12-10: a test push failed (403, connector read-only) → fallback active: whole project kept in the sandbox tree, delivered as ZIP + commit messages per phase (this is also what the owner proposed). Re-test when write permission is granted.** |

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
