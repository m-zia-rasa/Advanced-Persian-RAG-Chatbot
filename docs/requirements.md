# Requirements, assumptions and risks (step 0.3)

Version 1 · 2026-12-10 · Sources: `docs/PROJECT_PROFILE.md`, `docs/audit/zeb-hazara-audit.md`, `IMPLEMENTATION_PLAN.md`, `[V0 §1, §16.4, §19]`, `[RM §3, §14.3, §18, §21]`.
Priorities: **M** = must for V1, **S** = should, **C** = could / later. "Step" = plan step where it is built or proven.

## 1. Purpose and context

A reusable assistant platform that answers Persian/Dari questions **only from a customer's own approved documents**, with verifiable citations, and that a customer can keep up to date by swapping documents — without code changes. First pilot tenant: the fictional shop «بازار آنلاین نمونه» (synthetic data). The owner (RASA) builds it as a showcase («نمونه‌کار») that can grow into a product.

| Role | Who | Needs |
|---|---|---|
| Platform owner | RASA (solo developer) | Reusable core, low running cost, clear steps, honest quality numbers |
| Tenant admin | Customer staff (simulated by the owner in the pilot) | Add/replace/delete documents, see status and warnings, approve, roll back |
| End user | Customer's clients/staff | Ask in Persian or Dari, get a correct, cited, short answer or an honest "not in the documents" |
| Integrator | Customer's developer (later) | Stable API and embeddable widget |

## 2. Scope of V1

**In:** Mode A document assistant · languages Persian (`fa-IR`) and Afghan Dari (`fa-AF`) · formats DOCX, digital PDF, TXT (scanned PDF/OCR sequenced last, D-008) · multi-tenant with isolation · admin portal + chat UI (RTL) + public API + widget · evaluation harness · pilot on synthetic data.

**Out of V1 (explicitly):** live business data/actions such as order status, balance, stock, payments (Mode B, optional later) · other languages (Pashto, English, Arabic — to be added later by configuration, D-022) · voice · native mobile apps · multi-region/Kubernetes · advanced RAG techniques not proven by measurement (HyDE, multi-hop agents, etc.) · real customer data (until privacy terms are agreed).

## 3. Functional requirements

| ID | Requirement | Pri | Step |
|---|---|---|---|
| FR-01 | A tenant is created with its own admins, users, roles, documents, settings and language profile. | M | 1.3–1.5, 8.5 |
| FR-02 | The tenant of every request is derived from verified server-side identity; data of other tenants is never readable or writable. | M | 1.4–1.7 |
| FR-03 | Roles: platform admin, tenant owner, tenant admin, knowledge editor, end user; optional per-document/group access rules. | M | 1.5 |
| FR-04 | Admins upload DOCX, PDF, TXT through the portal or API; a watched folder import exists as a convenience. Swapping documents is the only action needed to change the assistant's knowledge. | M | 3.2, 7.1, 7.4 |
| FR-05 | Every uploaded file is validated (type, size, pages, malformed/encrypted/macro files) and ends in an explicit state; nothing silently fails. | M | 3.2, 3.3 |
| FR-06 | Extraction quality is checked; doubtful documents go to `review_required` and need approval before activation. | M | 3.9, 3.10, 8.4 |
| FR-07 | Editing a document creates a new immutable revision; activation is atomic; the previous revision can be restored. | M | 7.2 |
| FR-08 | Deleting a document or revoking access removes it from retrieval immediately and from all derived data (vectors, text index, caches). | M | 7.3 |
| FR-09 | Persian/Dari text is normalized for search without ever altering the original text; codes, numbers, SKUs and dates are protected. | M | 2.1–2.4 |
| FR-10 | Users may write in Persian or Dari; answers are in Dari when possible, otherwise Persian. | M | 2.6, 6.4 |
| FR-11 | Search combines meaning-based, keyword and exact-identifier retrieval, always filtered by tenant, permission and active revision. | M | 4.5, 5.5–5.7 |
| FR-12 | Answers use only retrieved evidence; every factual claim has a citation to document, revision, page/section and exact excerpt, created and validated by the application. | M | 6.5, 6.6 |
| FR-13 | The assistant abstains or qualifies when evidence is missing, partial, conflicting, stale, or requires live data; it never invents prices, dates, codes or policies. | M | 5.10, 6.4 |
| FR-14 | Compound questions are split, each part is answered or marked unanswered. | S | 5.3, 6.7 |
| FR-15 | Short follow-up questions are understood within the conversation; history never overrides evidence. | S | 5.4 |
| FR-16 | The chat UI streams answers, shows citation cards with excerpts, handles errors, and collects feedback. | M | 8.2, 8.3 |
| FR-17 | The admin UI shows document status, extraction preview and warnings, review queue, revisions, rollback and deletion. | M | 8.4 |
| FR-18 | A versioned public API with tenant-scoped keys and an embeddable widget. | S | 8.6, 8.7 |
| FR-19 | Glossary/alias support per tenant exists but an empty glossary is valid. | C | 2.6 |
| FR-20 | An evaluation harness scores retrieval and answers on versioned datasets, with Dari and Persian reported separately. | M | 2.8, 5.11, 9.3 |
| FR-21 | A connector contract for live business data exists (design only unless the pilot needs it); live questions return `requires_live_data` otherwise. | C | 8.8 |
| FR-22 | Audit events for tenant-affecting actions; traces for each answer (versions, scores, timings) without storing raw private content by default. | M | 1.9, 9.4 |

## 4. Non-functional requirements (provisional — confirm with the pilot customer, `[RM §14.3]`)

| ID | Area | Target (provisional) |
|---|---|---|
| NFR-01 | Retrieval | Recall@10 ≥ 0.90 overall on answerable pilot questions; critical categories ≥ 0.95; Dari and Persian reported separately |
| NFR-02 | Citations | 100 % of citation IDs resolve to the exact revision/page/section; citation precision ≥ 0.98 on reviewed claims |
| NFR-03 | Faithfulness | ≥ 0.95 of claims supported by cited evidence |
| NFR-04 | Abstention | ≥ 0.95 accuracy on unanswerable/out-of-scope cases; no invented order/price state |
| NFR-05 | Security | Zero cross-tenant access in all automated negative tests; deletion/permission-revocation/cache-invalidation tests pass |
| NFR-06 | Lifecycle | Add/edit/delete/rollback tests pass; no partially indexed revision becomes active |
| NFR-07 | Capacity | First baseline: 100 concurrent active sessions with p95 latency/error targets agreed later; generation concurrency measured separately (**see A-07: free LLM tiers may not allow this**) |
| NFR-08 | Operations | Backup restore, rollback, alerting and incident steps demonstrated before pilot sign-off |
| NFR-09 | Privacy | No full documents/queries in logs by default; retention limits; secrets never in git |
| NFR-10 | Reproducibility | Pinned versions of dependencies, models, parsers; same input + same versions → same index |
| NFR-11 | Portability | Runs from Docker containers on a developer machine, a cloud server, or a customer's own server |
| NFR-12 | Cost | Pilot and development should run on free/low-cost services (owner constraint); paid components only after measurement justifies them |

## 5. Constraints

- Owner machine: Windows 11 laptop, i7 8th gen, 16 GB RAM, no GPU; Colab free GPU occasionally (`docs/PROJECT_PROFILE.md`).
- LLM: prefer free hosted APIs behind a provider-neutral adapter; the agent's sandbox cannot call them or Hugging Face (`docs/WORKFLOW.md` §4) → real-model runs are `RUN-LOCALLY`.
- One developer; work in small verified steps; delivery by ZIP + commit messages per phase (D-023).
- Repo is public for now: **only synthetic data, no secrets**.
- Persian/Dari only; no formal native reviewer (D-016): Dari quality claims say "reviewed by owner only".
- Licences must allow the intended commercial use before a model/library is adopted (N12).

## 6. Assumptions register

| ID | Assumption | Basis | Risk if wrong | Validate by | Owner |
|---|---|---|---|---|---|
| A-01 | The laptop can run Postgres, Redis and object storage in Docker (via WSL2) alongside the API. | 16 GB RAM, i7 | Slow/unstable dev | Step 1.2 | Owner |
| A-02 | Embedding models up to ~0.5–0.6 B parameters run acceptably on the laptop CPU for small corpora; bigger ones need Colab/GPU. | General experience; unmeasured | Re-index too slow | Step 4.7 | Claude + owner |
| A-03 | A free hosted LLM API can give acceptable Dari answers for demos. | Owner preference; old demo used Gemini/Groq | Poor Dari quality or quota blocks | Steps 0.5, 6.8 | Claude |
| A-04 | Free-tier terms allow the pilot's data use — **true only for synthetic/public data**: Gemini unpaid quota may be used for product improvement with human review (D-025); Groq free has no-training terms. | Verified in step 0.5 (2026-12-10) | Policy/legal issue with real data | Re-read terms before real data (10.1) | Claude |
| A-05 | Cloud pilot hosting can be done at ~zero cost (e.g. a free/low tier). | Owner expectation | Cost or cold-start limits | ADR-007 (0.7) | Claude + owner |
| A-06 | Customers will accept cloud hosting; some will require own-server hosting. | General market knowledge, not data-backed | Wrong packaging | Docker packaging (NFR-11); customer interviews later | Owner |
| A-07 | 100 concurrent sessions cannot be proven with free LLM tiers (example Groq free limit: 8,000 tokens/min ⇒ ~2 RAG requests/min by my estimate); the load test will use a measured stub or a paid/local model. | Step 0.5 research (limits must be re-checked live) | Capacity claim unproven | Step 9.5 | Claude |
| A-08 | Typical customer knowledge bases are small (tens to a few hundred documents, mostly digital DOCX/PDF/TXT). | Pilot shop scale | Under-sized design | Pilot (Phase 10) | Owner |
| A-09 | Word-made PDFs have cleaner text layers than the LibreOffice-made fixtures. | None yet (L-001) | PDF extraction unreliable | Steps 3.6, 3.8 with real PDFs | Owner supplies samples |
| A-10 | The owner's informal Dari read-through is enough for the pilot. | D-016 | Unnatural or wrong Dari unnoticed | Seed set read-through (0.4); revisit before a real customer | Owner |
| A-11 | The synthetic shop corpus is representative enough to choose models and chunking. | 6 small docs | Over-fitting to toy data | Add real/anonymised documents in 3.8 and 10.1 | Owner |
| A-12 | Postgres + pgvector + Postgres full-text search are sufficient at pilot scale. | `[V0 §3.3]`, `[RM §5]` | Need OpenSearch/Qdrant | Steps 4.5–4.7, 9.5 | Claude |

## 7. Risk register (seeded from `[RM §21]`, extended)

| ID | Risk | L | I | Mitigation | Step |
|---|---|---|---|---|---|
| R-01 | Dari quality lags Persian and is hidden in averages | M | H | Separate Dari metrics; glossary feature; owner read-through; revisit reviewer before customers | 2.6, 9.3 |
| R-02 | PDF text layer is wrong (lam-alef swaps, glued digits) or OCR/RTL tables corrupt values | **H** | H | Multi-extractor test, garbling detector, OCR/review route, page images | 3.6–3.9 |
| R-03 | Embedding leaderboard misleads for Persian retrieval | M | M | Own benchmark on fixed queries | 4.7 |
| R-04 | Chunking loses exceptions/procedure dependencies | M | M | Structure-aware parent-child chunks, multi-hop tests | 4.2, 4.8 |
| R-05 | Stale answers after document updates | M | H | Immutable revisions, atomic activation, cascade delete, reconciler | 7.2–7.5 |
| R-06 | Tenant leakage | L | **Critical** | Server-side tenant, RLS, prefilters, adversarial tests | 1.4–1.7, 9.1 |
| R-07 | Indirect prompt injection via documents | M | H | Untrusted-data handling, delimiters, quarantine, red-team in CI | 6.9, 9.2 |
| R-08 | Model/dependency licence blocks commercial use | M | H | Registry + licence checks at every adoption | 0.5, 10.4 |
| R-09 | LLM cost/latency/quota surprises (free tiers) | **H** | M | Provider adapter, caching with permission scope, quotas, measured stub for load tests | 6.1, 9.5 |
| R-10 | Scope creep into a transaction bot | M | M | Keep Mode B separate and out of V1 | 8.8 |
| R-11 | Solo-developer overload / plan too large | **H** | H | Small steps, gates, milestones M1–M3, optional steps, phase deliveries | all |
| R-12 | Public repo exposes something sensitive | L | H | Synthetic data only, `.gitignore`, secret scan before each delivery | all |
| R-13 | Free API keys leaked or abused through a public chat endpoint | M | M | Keys only in `.env`/host secrets, per-IP/tenant rate limits, daily caps | 1.9, 6.1, 8.6 |
| R-14 | Windows/Docker setup problems stall development | M | M | Verify in 1.2; fallback to managed Postgres (ADR-007) | 1.2, 0.7 |

## 8. Open questions

1. Real expected users and peak concurrency for the first real customer (needed to fix NFR-07).
2. Monthly budget ceiling for hosting and LLM (needed for ADR-007/008).
3. Whether a real customer's documents can be used for the pilot, and under which privacy terms.
4. Whether scanned PDFs are common in the first real customer's documents.
