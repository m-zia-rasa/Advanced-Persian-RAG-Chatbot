# Persian / Afghan Dari RAG Chatbot
## Final Product Architecture & Step-by-Step Implementation Plan

**Document type:** Engineering implementation contract  
**Status:** Approved blueprint for repository implementation  
**Prepared:** 07 December 2026  
**Primary language:** Persian, with first-class Afghan Dari support  
**Target product:** Reusable, configurable, multi-tenant, evidence-grounded RAG platform

---

## 0. Purpose, scope, and how to use this file

This file consolidates the requirements in:

1. `An Advanced RAG Chatbot for Persian(1).docx` — the original product idea, company/customer-support scenarios, initial document and query flow, Afghanistan/Dari requirement, directory-based knowledge-base workflow, document add/edit/delete concern, Zeb-Hazaragi reference project, and the commercial/scalability question.
2. `Pasted text(20261206-211743).txt` — the 14-phase Master Engineering Prompt covering Persian NLP, ingestion, advanced retrieval, generation, security, memory, architecture, interface, evaluation, monitoring, tests, documentation, implementation workflow, and acceptance criteria.
3. The previously prepared architecture roadmap — used as a cross-check for tenancy, document lifecycle, commercial readiness, acceptance thresholds, and operating risks.

This is the project's **single implementation source of truth**. Keep it in the repository root as `IMPLEMENTATION_PLAN.md`. Implement the phases in order. Update the checkboxes, decisions, known limitations, and phase reports as work progresses.

### Engineering execution contract

- Inspect the existing repository before creating, deleting, or replacing code.
- If the existing Zeb-Hazaragi project is available, audit it and preserve useful behavior. Do not assume its internals; verify them.
- Prefer a modular monolith with clear interfaces over premature microservices.
- Do not select an embedding model, reranker, parser, or database because it is fashionable. Benchmark it against the project's Persian/Dari data.
- Do not implement every advanced RAG technique automatically. Add a technique only when controlled evaluation shows measurable benefit that justifies its latency, cost, and operational complexity.
- Do not silently drop malformed files, pages, tables, footnotes, or failed jobs.
- Do not claim extraction is complete or an answer is correct merely because an LLM generated fluent Persian.
- Do not call a component implemented until code exists, relevant automated tests pass, and the behavior is demonstrated.
- Do not replace implementation with pseudocode, hardcoded answers, fake citations, placeholder endpoints, or TODO-only files.
- When an external provider, API key, model, or infrastructure is unavailable, implement its provider interface where appropriate and clearly mark the integration as unverified. Never report it as tested.
- After every phase, report: files changed, behavior implemented, tests executed, evaluation results, security implications, known gaps, and whether the exit gate passed.

### Project configuration (must be externalized)

| Setting | Default / policy | Configurable per deployment? |
|---|---|---|
| Project name | `persian-dari-rag` | Yes |
| Knowledge domain | General organizational knowledge; domain profiles for retail, telecom, education, religious, legal, etc. | Yes |
| Primary language | Persian | Yes, per tenant |
| Persian locale | Afghan Dari or Iranian Persian profile | Yes, per tenant/user |
| Additional languages | Arabic and English when required | Yes |
| Sources | DOCX, PDF, TXT initially; Markdown, HTML, CSV, JSON and database connectors as supported extensions | Yes |
| Deployment | Local/on-premises first; cloud-compatible | Yes |
| Tenant/user volume | Unknown; initial load-test baseline includes 100 concurrent active sessions | Yes, via capacity plan |
| LLM provider | Provider adapter; local or approved hosted model | Yes |
| Embedding model | Benchmark-selected and version-pinned | Yes, with index versioning |
| Reranker | Optional, benchmark-selected | Yes |
| Vector store | PostgreSQL + pgvector first; Qdrant as scale/feature option | Yes, behind interface |
| Lexical search | Custom Persian-normalized PostgreSQL lexical index first; OpenSearch option after evaluation | Yes |
| Storage | S3-compatible object storage; MinIO for local/on-prem development | Yes |
| Queue/cache | Redis + Celery baseline; lighter queue acceptable if justified | Yes |
| Frontend | React/Next.js, Persian RTL | Yes |
| Tenant isolation | Shared application with identity-derived tenant scope and enforced database/index filters; stronger dedicated isolation tier when contract requires | Yes, within safe limits |

---

## 1. Product definition and non-negotiable boundaries

### 1.1 What we are building

Build a reusable Persian-first knowledge retrieval and answer platform that a company or organization can deploy by creating a tenant, configuring its policy and integrations, and adding its own documents. The customer should not need a new RAG implementation for each deployment. Differences between customers should normally be limited to:

- Tenant configuration, language and Dari terminology profile.
- Knowledge-domain prompt/policy settings.
- Document uploads, folders, metadata and access-control groups.
- Branding and interface settings.
- Authentication/authorization mapping.
- Optional company-specific API connectors and domain-specific evaluation cases.

The core ingestion, normalization, chunking, indexing, retrieval, reranking, evidence checking, generation, citations, evaluation and observability pipeline remains reusable.

### 1.2 Product modes

**Mode A — Knowledge assistant (first production release):** answers FAQs, policies, terms, procedures, product/service descriptions, shipping rules, published tariffs, manuals and other facts actually present in approved, indexed documents.

**Mode B — Connected business assistant (later controlled extension):** can read current data or perform actions through authenticated company APIs, e.g. current stock, live price, order tracking, SIM balance, package activation, payments, or customer-specific account status. These operations are not ordinary document RAG. They require a separate deterministic integration layer, user authorization, input validation, audit records, rate limits, idempotency and explicit confirmation for high-impact actions.

### 1.3 Correctness boundary

The original goal says that the chatbot should answer “any kind of Persian question” correctly and should not add or miss information. Treat that as the desired quality objective, not as a guarantee that can be promised. A RAG system can only answer reliably from authorized, successfully processed evidence. It must:

- Answer when evidence is sufficient.
- Give a partial answer and identify missing parts when evidence is incomplete.
- Abstain clearly when the knowledge base lacks evidence.
- Surface source conflicts instead of silently choosing one.
- Avoid using general model knowledge as if it came from the customer knowledge base.
- Refuse or route requests outside its configured scope.

A document-only system cannot know a live SIM balance, current stock, an unrecorded price change, or a user's order status. It must never invent such information.

### 1.4 Initial input workflow

Retain the original directory-based idea:

```text
knowledge_base/
  <tenant-or-company>/
    DOCX/
    PDF/
    TXT/
```

Support this as a convenient import convention, but do not use folders as the only source of truth. Persist tenant, category, language, ACL, document type, version, effective date, and lifecycle state as metadata. Also provide an administrator upload/API workflow and scheduled folder synchronization or a watcher where supported. Folder moves or names must not accidentally change permissions or tenant identity.

---

## 2. Source cross-check: retained requirements and necessary corrections

### 2.1 Original product document — every important concern retained

| Original concern or requirement | Implementation location in this plan |
|---|---|
| Company/organization/online-shop customer questions about products, delivery, prices, costs, shipping, rules and policies | Sections 1 and 12; customer-domain evaluation set |
| Afghanistan telecom examples such as charging, free calls, internet activation and balance checks | Sections 1.2 and 12; static instructions in RAG, live/account-specific status via authorized telecom APIs |
| General ChatGPT does not know private company information unless supplied | Section 1; tenant-owned knowledge and evidence-only default |
| Customer puts its information in documents rather than building a new bot for every company | Sections 1 and 9; tenant onboarding and configuration |
| DOCX, PDF and TXT initial formats | Section 8; mandatory parser tests |
| Documents may be grouped into DOCX/PDF/TXT folders | Section 1.4; folder import convention |
| Humans should check documents for corruption, clear headings, subheadings, text and tables | Section 8.2; preview, extraction report and human review queue |
| Extract headings, subheadings, text, tables and all available information | Section 8.2; structural extraction, coverage checks and review-required status |
| Clean Persian without corrupting/removing information | Section 7; immutable raw text and versioned retrieval views |
| Structure-aware chunking and metadata preservation | Section 9 |
| Use a strong Persian embedding model and suitable database | Sections 10 and 11; benchmark-driven model and storage choice |
| Preprocess the query consistently with document processing | Section 12; shared normalization specification with separate query/document adapters |
| Detect multiple questions and search each part separately while treating it as one user request | Section 12.2; conditional decomposition and one synthesized parent response |
| Use the same embedding model for query and indexed text | Sections 10 and 11; immutable embedding model/index version pairing |
| Combine semantic and keyword retrieval | Section 11; dense + lexical/exact retrieval and rank fusion |
| Afghan Dari has differences in words/accent; support it where practical | Section 7.5 and 14; Dari locale, glossary, native-speaker tests and separate scores |
| After deployment, administrator may add, edit or delete documents | Section 9.5; immutable revisions and atomic document lifecycle |
| Existing Zeb-Hazaragi simple RAG works; reuse ideas and preserve functionality | Phase 0; repository audit and regression baseline before change |
| Aim to handle hundreds of users in real production | Sections 4, 17, 18; concurrency/load testing, quotas, SLOs and measured capacity |
| Product should be sellable/deployable for different companies | Sections 4, 5, 19; multi-tenancy, licensing, onboarding, support and operational readiness |

### 2.2 Master Engineering Prompt — all 14 phases retained

The following requirements are explicitly included in the implementation phases and detailed sections below:

1. **Requirements/system design:** repository inspection, existing-vs-new determination, preservation of functionality, risk identification, justified architecture decisions, configurable project parameters.
2. **Persian NLP:** Yeh/Kaf variants, Unicode, diacritics, ZWNJ, punctuation, whitespace, mixed scripts, digits, morphology, tokenization, compounds, cautious stemming/stop words, original plus normalized text, Arabic/English passages.
3. **Ingestion:** PDF, scanned PDF, DOCX, TXT, Markdown, HTML, CSV, JSON and structured database records where applicable; titles, authors, dates, types, chapters, sections, headings, pages, tables, lists, footnotes, references, IDs and ACL metadata; chunking strategies and robust indexing.
4. **Advanced RAG:** query understanding, intent, rewrite, expansion, decomposition, entities, history resolution, embedding evaluation, dense/sparse/BM25, metadata filters, RRF, advanced retrieval experiments, reranking and calibrated evidence confidence.
5. **Generation:** grounded fluent Persian, partial answers, uncertainty, abstention, conflicting sources, source-first mode, citations and traceable mappings.
6. **Prompt/security:** configurable system prompt, injection defenses, malicious documents, leakage prevention, retrieval-time authorization, secret protection and safe tools.
7. **Conversation/memory:** conversation IDs, session isolation, relevant history, rewriting, summaries, context management and retention policy.
8. **Technical architecture:** Python/FastAPI/Pydantic, custom orchestration or framework only when justified, vector and lexical storage, Redis/worker queue, frontend, Docker and modular interfaces.
9. **UI:** full RTL, Persian type, mixed Persian/English, responsive design, streaming, history, sources, copy, feedback, errors and upload where exposed.
10. **Evaluation:** Persian gold data, simple/exact/multi-hop/ambiguous/incomplete/conflicting/unanswerable/multilingual/multi-turn tests, retrieval and generation metrics, native review and ablations.
11. **Observability/performance:** latencies, usage, versions, retrieved sources, scores, citations, ingestion failures, cost, concurrency, memory, throughput and cache effectiveness.
12. **Testing:** unit, integration, security and Persian-specific test coverage.
13. **Delivery:** architecture, repository structure, setup, environment, database, ingestion, reindexing, API, frontend, deployment, tests, evaluation, security, limitations and future roadmap; README, env template, Docker, lockfiles, migrations, tests and sample data.
14. **Workflow/acceptance:** the 15-step implementation order, phase-by-phase testing/reporting, no pseudocode or fake claims, provider interfaces for unavailable services and explicit final acceptance criteria.

### 2.3 Master Prompt 15-step workflow — explicit mapping

The original Master Engineering Prompt specifies this implementation order. The phased roadmap below groups related engineering work, but preserves every step. Security foundations are intentionally started in Phase 1 and hardened again in Phase 9 rather than postponed until the end.

| Master Prompt step | Work required | Roadmap phase(s) |
|---|---|---|
| 1. Inspect repository and requirements | Audit repository, existing behavior, requirements, data and risks | Phase 0 |
| 2. Present architecture and decisions | Architecture diagram, threat model and ADRs | Phase 0 |
| 3. Define schema and component interfaces | Tenant/data schema, migrations and typed adapters | Phase 1; continued in Phases 3–6 |
| 4. Implement Persian text processing | Normalization, tokenization, morphology, Dari profile and tests | Phase 2 |
| 5. Implement ingestion and parsing | DOCX/PDF/TXT, OCR, quality review and async jobs | Phase 3 |
| 6. Implement chunking and metadata | Structure-aware, table-aware and parent-child chunking | Phase 4 |
| 7. Implement embeddings and indexing | Candidate benchmark, versioned embeddings, dense and lexical indexes | Phase 4 |
| 8. Implement hybrid retrieval | Dense + lexical + exact lookup and rank fusion | Phase 5 |
| 9. Implement reranking and advanced retrieval | Reranker and measured optional enhancements | Phase 5 |
| 10. Implement grounded generation | Evidence-grounded answer service, partial answers and abstention | Phase 6 |
| 11. Implement citations and conversational memory | Citation resolver, source validation, conversation isolation/history policy | Phases 6 and 8; memory module in platform |
| 12. Implement API and UI | FastAPI contracts, chat/admin UI, widget and docs | Phase 8 |
| 13. Implement security/access control | Auth/RLS/ACL foundation early; injection, privacy and red-team hardening | Phases 1 and 9 (continuously) |
| 14. Implement evaluation and testing | Gold set, automated tests, native-speaker review and ablations | All phases; full gate in Phase 9 |
| 15. Optimize and document deployment | Load/cost tests, SLOs, backup, rollback, runbooks and release docs | Phases 9 and 10 |

### 2.4 Important corrections to the initial assumptions

| Initial assumption | Correct implementation rule |
|---|---|
| “Extract everything and lose nothing.” | No parser/OCR can guarantee zero omissions. Preserve original bytes and page images; measure page/element coverage; detect anomalies; send low-confidence pages/tables to human review. Never silently activate incomplete extraction. |
| One cleaner can be run identically on all text. | Use one versioned normalization specification but separate document/query adapters. Preserve raw text and source offsets. Generate safe search variants instead of overwriting originals. |
| Every compound message should always be split. | Decompose only when independent subquestions exist. Keep the parent request and dependencies, retrieve evidence per subquestion, then synthesize one answer with coverage checks. |
| Dense similarity plus keyword matching is automatically accurate. | Benchmark dense, lexical and exact-field retrieval separately and together. Use rank fusion such as RRF as a starting point, not a guaranteed winner. |
| Highest embedding leaderboard score means best Persian retriever. | Compare retrieval-specific task results and the customer's own Dari/domain data; also compare latency, memory, dimension and model license. |
| A similarity score is a confidence probability. | Similarity and reranker scores are ranking signals, not universal probabilities. Calibrate evidence/abstention thresholds on labeled cases. |
| More chunking/retrieval methods automatically improve quality. | Start with structure-aware chunks and hybrid retrieval; add parent-child, HyDE, multi-query, contextual compression or multi-hop only after controlled ablation tests. |
| A document-only bot can handle all business questions. | Static policies can be answered from files; current/live/customer-specific facts and account actions need authorized API integrations. |
| A single-tenant prototype is production-ready for SaaS. | Tenant identity, roles, ACLs, RLS or equivalent enforced filters, cache isolation, document lifecycle, quotas, audit and adversarial isolation tests are mandatory. |

---

## 3. Target architecture

### 3.1 Logical architecture

```text
Persian/Dari users
  ├── Web chat (RTL)
  ├── Admin portal
  ├── Embedded website widget
  └── Customer API / mobile client
          |
          v
API Gateway / FastAPI
  ├── Authentication and tenant resolution
  ├── Authorization / RBAC / ACL
  ├── Rate limits and quotas
  └── Request/session validation
          |
          v
Application use cases / RAG orchestrator
  ├── Query normalization and locale profile
  ├── Conversation context resolution
  ├── Intent / query type / decomposition
  ├── Exact-identifier retrieval
  ├── Dense retrieval + lexical retrieval
  ├── Fusion + reranking
  ├── Evidence coverage / sufficiency gate
  ├── Context construction
  ├── Grounded answer generation
  ├── Citation resolution and validation
  └── Answer safety / format validation
          |
          +--------------------------+
          |                          |
          v                          v
Document ingestion pipeline       Operations / trust
  ├── upload / folder sync          ├── evaluation harness
  ├── file validation/quarantine    ├── audit logs / traces
  ├── parse / OCR                   ├── metrics / alerts
  ├── structure extraction          ├── tenant configuration
  ├── Persian/Dari preprocessing    ├── backup / restore
  ├── human review if needed        └── reconciliation jobs
  ├── chunk / metadata
  ├── embedding / lexical index
  └── staged revision activation
          |
          v
Data services
  ├── PostgreSQL + pgvector (system of record and V1 vector index)
  ├── S3-compatible object storage (originals, page renders, artifacts)
  ├── Redis + background worker queue
  └── Optional OpenSearch / Qdrant after benchmarks justify them
          |
          v
Provider adapters
  ├── LLM generation
  ├── Embedding model
  ├── Reranker
  ├── Parser/OCR engine
  └── Optional authenticated business APIs
```

### 3.2 Architectural style

Start with a **modular monolith plus background worker process**. Keep clear package boundaries and typed interfaces. This is simpler to develop, test and deploy than premature microservices while still allowing modules to be extracted later. Separate synchronous user-facing query work from asynchronous heavy ingestion/OCR/re-index work.

### 3.3 Recommended V1 technology stack

| Layer | V1 recommendation | Change only when |
|---|---|---|
| Runtime/backend | Python 3.12+ (pin exact patch/runtime), FastAPI, Pydantic v2 | Compatibility/security or measured workload requires change |
| ORM/migrations | SQLAlchemy 2 + Alembic | Another well-supported migration strategy is justified |
| Primary database | PostgreSQL | Tenant/data volume, availability or operational requirements justify another system |
| Vector search | pgvector | Query latency/recall/filtering or index scale shows a need for Qdrant |
| Lexical search | PostgreSQL full-text over a custom Persian-normalized token field, exact identifier fields | OpenSearch's Persian analyzer or another BM25 engine wins on labeled Dari/Persian queries and operational cost |
| Object storage | S3-compatible; MinIO local/on-prem | Cloud/customer environment mandates another object store |
| Async jobs/cache | Redis + Celery | Workload is small enough for a lighter queue, or needs a different task engine |
| Persian NLP | Versioned custom normalization + Hazm as a candidate library | Benchmarks show a better compatible component |
| PDF/DOCX parsing | Parser adapter; evaluate current maintained tools against actual files | A parser passes the project's extraction fixture and license checks |
| OCR | OCR adapter; PaddleOCR Arabic recognition is a candidate for Persian/Arabic testing | Actual document benchmark identifies a better engine |
| Frontend | React/Next.js, TypeScript, RTL design system | Existing Zeb-Hazaragi frontend is worth preserving or deployment constraints dictate another stack |
| Deployment | Docker, Compose for local, production orchestration documented | Deployment scale or customer environment requires Kubernetes/other orchestration |
| Orchestration | Small custom pipeline with typed interfaces | A framework demonstrably reduces complexity without hiding retrieval/security behavior |

**Do not install LangChain or LlamaIndex by default.** They can be used if they reduce implementation effort, but keep retrieval, permission filtering, citation mapping, prompts and evaluation under explicit project control.

**PostgreSQL lexical caveat:** do not assume PostgreSQL has a ready-made, high-quality Persian analyzer. The initial lexical field must be tokenized/normalized by our Persian layer and tested. If an actual BM25 engine is required, OpenSearch documents a built-in Persian analyzer; its default normalization, ZWNJ handling, stemming and stop-word behavior must be customized and tested so that product identifiers, names, legal/religious terms and Dari words are not destroyed.

**Vector-store caveat:** PostgreSQL/pgvector is a pragmatic V1 baseline, not a permanent constraint. pgvector exact search is useful as a recall baseline; HNSW/IVFFlat approximate indexes trade recall for speed and must be tuned with tenant/ACL filters applied. Move to Qdrant only when measurements or dense+sparse/vector scaling justify an extra service.

---

## 4. Multi-tenant SaaS foundation

This requirement is essential to the goal of selling/deploying one platform for many organizations.

### 4.1 Tenant identity

- Every customer organization is a `tenant`.
- Every tenant-owned row and every object/index record must carry a tenant identity.
- Resolve tenant identity from the authenticated user's membership/token/session on the server. Never trust a client-supplied `tenant_id` as authorization.
- Users may belong to more than one tenant; select tenant from a validated membership context.
- Every request, background job, cache key, object-storage path, audit event and retrieval operation must preserve tenant scope.

### 4.2 Roles and access control

Initial roles:

- `platform_admin`: platform-level operations; tightly restricted and audited.
- `tenant_owner`: tenant configuration, billing/usage and administrator management.
- `tenant_admin`: document administration, users/roles where permitted, settings and evaluation.
- `knowledge_editor`: upload, revise, preview, approve or remove documents within assigned scope.
- `end_user`: ask questions and read only allowed sources.

Add document/group ACLs as needed. Enforce permissions **before retrieval results enter the generation context**, not only in the system prompt. Apply authorization in database and search filters, and re-check before resolving citations or source downloads.

### 4.3 Database isolation

Use PostgreSQL Row-Level Security (RLS) for tenant-owned data as defense in depth. Configure application runtime roles carefully:

- The API role must not be a superuser and should not own tenant tables.
- Use `ENABLE ROW LEVEL SECURITY` and `FORCE ROW LEVEL SECURITY` where appropriate.
- Set tenant context transaction-locally to avoid connection-pool tenant leakage.
- Include both `USING` and `WITH CHECK` policies for read/write operations.
- Test SELECT, INSERT, UPDATE, DELETE and background-worker access across tenant boundaries.
- Do not assume RLS protects `TRUNCATE`, superusers, `BYPASSRLS` roles or every administrative operation. Restrict those privileges and audit administrative paths.

If Qdrant/OpenSearch is added, apply tenant and ACL filters in the search request before ranking/generation, maintain a verified synchronization process, and test that the vector/lexical index cannot return another tenant's content. PostgreSQL RLS does not automatically secure an external search engine.

### 4.4 Isolation tiers

The default can be shared infrastructure with strict tenant partitioning and RLS. Support stronger dedicated database, vector index, object bucket, encryption key or deployment isolation for customers whose contracts, risk, data residency or compliance requirements demand it. Do not promise a security tier that has not been implemented and tested.

---

## 5. Data model and provenance requirements

Use migrations and explicit foreign keys. A reasonable initial relational schema is:

| Entity | Important fields / relationships |
|---|---|
| `Tenant` | id, slug, name, plan, status, locale, policy profile, model settings, created_at |
| `User` | id, auth_subject, email/username, status, created_at |
| `Membership` | user_id, tenant_id, role, groups, status, permission_version |
| `Document` | id, tenant_id, source, logical_name, owner, active_revision_id, status, ACL, category, retention policy |
| `DocumentRevision` | id, document_id, revision_number, SHA-256, storage URI, size, MIME, parser/normalizer version, effective date, approval state |
| `IngestionJob` | id, tenant_id, revision_id, state, retries, warnings, errors, start/end timestamps, trace_id |
| `DocumentNode` | id, revision_id, type, raw text, normalized text, page, heading path, bounding box, parent, offsets |
| `Chunk` | id, tenant_id, revision_id, parent_id, text, metadata, ACL, source offsets, pipeline versions |
| `EmbeddingIndex` | chunk_id, embedding model ID/revision, dimensions, vector, index generation |
| `LexicalIndex` | chunk_id, normalized tokens/tsvector, exact terms, analyzer version, index generation |
| `Conversation` | id, tenant_id, user_id, created_at, retention state |
| `Message` | id, conversation_id, role, redacted content under policy, timestamp |
| `AnswerTrace` | trace_id, tenant_id, original query, subqueries, retrieved IDs/scores, model versions, latency/cost, decision |
| `Citation` | trace_id, citation_id, revision_id, chunk_id, page/section/offset, quote hash/text excerpt |
| `Feedback` | user/tenant, trace, rating, issue category, optional comment |
| `EvaluationCase` | question, language profile, expected answer, gold source/chunk IDs, type, split |
| `AuditEvent` | actor, tenant_id, action, resource, authorization decision, timestamp, request/trace ID |

Every generated chunk and citation must point to a specific immutable document revision, not just a filename. Preserve page numbers, heading path, paragraph/table identity, character offsets and bounding boxes where available. A citation must still resolve even after a later document revision becomes active, subject to access and retention policy.

---

## 6. Persian and Afghan Dari language engine

Persian handling is a core system component, not a cosmetic cleaner. The source text must never be destructively normalized.

### 6.1 Preserve original and search representations

Store at least:

1. Original source bytes (immutable object storage).
2. Extracted original text, unchanged as far as the parser provides it.
3. Normalized retrieval text with a versioned transform specification.
4. Optional alternate retrieval views (e.g. digit-folded, ZWNJ-tolerant, no-diacritic) when they improve recall.
5. Character/source offsets that map normalized spans back to the original page/element.

Never use normalized text as a replacement for the source evidence shown to the user.

### 6.2 Normalization behaviors

Implement as independently testable, configurable transforms:

- Arabic Yeh `ي` and Persian Yeh `ی` variants.
- Arabic Kaf `ك` and Persian Kaf `ک` variants.
- Other Arabic/Persian letter variants where demonstrably necessary.
- Unicode normalization (start with NFC; test any compatibility normalization before enabling it broadly).
- Diacritics/tashkeel and tatweel: keep original; create optional search variants where domain-safe. Do not erase Arabic religious quotations from the evidence text.
- Zero-width non-joiner (ZWNJ / نیم‌فاصله): preserve it in source; index a controlled alternate representation for no-ZWNJ or space variation. Do not globally replace it without evaluation.
- Persian/Arabic/Western digits: provide normalized numeric lookup variants while preserving the original string, leading zeros and exact identifiers.
- Punctuation, whitespace and line-break variation.
- Mixed Persian, Arabic and Latin/English content.
- RTL/bidi control characters: safely handle display and indexing without changing stored source text.
- Frequent spelling variants and domain-specific terminology aliases.

Every transform must have tests and a version. When the transform changes, rebuild affected indexes reproducibly rather than mixing incompatible token versions.

### 6.3 Tokenization and morphology

Evaluate Hazm and any other candidate against actual Afghan Dari and Iranian Persian examples. Support sentence/word segmentation, tokenization, compounds, prefixes/suffixes, singular/plural forms and controlled stemming/lemmatization. Do not aggressively stem or remove stop words by default: small words, negation, suffixes, names, legal exceptions, product codes and religious terminology can change meaning.

Maintain multiple fields when useful: `raw_exact`, `normalized_exact`, `normalized_lexical`, and optionally `morphology_expanded`. Use the least destructive field for exact-match and legal/technical retrieval.

### 6.4 First-class Dari support

Do not treat Dari as only an accent difference. Implement:

- Tenant/user language profile: `fa-AF` (Dari), `fa-IR` (Iranian Persian), `ar`, `en`, or `auto` as required.
- Configurable Dari/Persian glossary and alias map, including organization-specific service/product terminology.
- User-language detection or explicit profile selection.
- Output style that follows the configured/user language rather than silently converting all responses to Iranian Persian.
- Mixed Dari/Iranian Persian query tests and vocabulary variants.
- Separate evaluation metrics for Afghan Dari and Iranian Persian. A high combined score must not conceal low Dari quality.

Example glossary pairs may include `موتر/خودرو`, `شفاخانه/بیمارستان`, and `پوهنتون/دانشگاه`; actual synonyms must be curated with native speakers and domain owners rather than treated as a complete universal dictionary.

### 6.5 Multilingual content

- Persian questions should retrieve relevant English or Arabic passages when the knowledge base includes them.
- English technical terms and product names may be embedded in Persian sentences.
- Preserve Arabic quotations embedded in Persian documents.
- Evaluate cross-lingual retrieval explicitly; do not assume a model supports every language equally because it is labeled multilingual.

---

## 7. Document ingestion, extraction, and data quality

### 7.1 Supported formats

**Mandatory V1:** PDF, scanned PDF, DOCX, TXT.  
**Add through adapters as needed:** Markdown, HTML, CSV, JSON, structured database records, web sources and other approved formats.

Never claim format support based only on file extension. Validate file signatures, MIME type and actual parser capability.

### 7.2 Input validation and quarantine

For every file:

- Validate extension, MIME and file signature.
- Enforce per-file and per-tenant size limits.
- Protect against malformed files, decompression bombs, embedded active content and parser exploits.
- Scan with malware tooling where available.
- Parse in a constrained worker environment; disable unnecessary outbound network access.
- Calculate SHA-256 and use it for content identity/deduplication.
- Preserve original bytes and upload metadata.
- Reject or quarantine unsupported/corrupted input with a precise report; never silently ignore it.

### 7.3 Extraction requirements

Extract and preserve, where available:

- Title, author, publisher/owner and publication/effective dates.
- Document type, category, language, tenant and access-control metadata.
- Chapters, sections, headings and hierarchy.
- Paragraphs and reading order.
- Page numbers and source locations.
- Tables, headers, rows, cells, merged cells and table footnotes.
- Lists, numbered procedures and steps.
- Footnotes, endnotes, references and citations.
- Images/figures and captions where relevant.
- Source identifiers and document revision.

For PDF extraction, preserve the original PDF and, where practical, page renders. For OCR, retain page-level output and confidence/anomaly information. For right-to-left Persian/Dari tables, test column order, numeric cell alignment, merged cells and footnotes specifically.

### 7.4 Quality gates and human review

“Extract everything” is an objective, not a safe assertion. Build extraction quality checks:

- Pages detected vs pages expected.
- Pages with no text or implausibly low text.
- Character replacement/garbling patterns.
- Reading-order anomalies.
- Table row/column and cell counts.
- Missing headings/sections or abrupt text truncation.
- OCR confidence and review-required flags.
- Cross-check of extracted content against page images for sample/low-confidence pages.

Provide a human review queue. Admin can preview the original document, extracted text, tables, warnings and page images before approving activation. Every document must end in one of: `active`, `review_required`, `failed`, `quarantined`, or another explicit terminal/intermediate state. A parser that returned an empty or suspicious result must not produce an active knowledge revision.

### 7.5 Parser/OCR strategy

Use parser adapters, not parser-specific logic scattered across the RAG code. Evaluate available maintained parsers (e.g. Docling or other suitable tools) against the actual DOCX/PDF set. For Persian/Arabic OCR, PaddleOCR PP-OCRv5's Arabic recognition model lists Persian among its supported languages and is a candidate, but it must pass our own scan/table benchmark. Compare OCR candidates on character error rate, table cell accuracy, reading order, latency and license. No parser/OCR tool is assumed correct without local tests.

---

## 8. Chunking and knowledge indexing

### 8.1 Chunking policy

Do not rely only on fixed character windows. Implement a baseline hierarchy:

1. Document -> chapter/section -> paragraph/table/procedure node.
2. Respect headings and semantic boundaries.
3. Keep table rows/headers together and attach explanatory footnotes.
4. Keep numbered procedures and prerequisites/exceptions together.
5. Use paragraph-aware recursive splitting only when a node exceeds a configurable token budget.
6. Preserve parent/child links for retrieval and context expansion.
7. Add overlap only when evaluation shows it prevents boundary loss; keep it configurable.
8. Add semantic/contextual chunking only after ablation shows a measurable gain.

### 8.2 Parent-child retrieval

Index small child passages for precision and link each to a parent section/table/procedure. Retrieve children, then expand to the parent or adjacent sibling passages when needed to preserve definitions, exceptions, dependencies or context. Keep returned context within the model token budget.

### 8.3 Chunk metadata

Every chunk must carry, at minimum:

- tenant_id;
- document_id and immutable revision_id;
- chunk_id and parent/section ID;
- document title and source file identifier;
- chapter, section and heading path;
- page number/page range where available;
- paragraph/table/list/footnote element type;
- original source offsets and/or bounding box;
- language/locale;
- document category/domain;
- effective date and approval/active status;
- access group/ACL information;
- source hash and parser/normalizer/chunker versions.

### 8.4 Duplicate handling

- Exact document duplicate: SHA-256 hash.
- Near-duplicate or renamed content: optional content fingerprint and review, not automatic destructive merge.
- Chunk duplicates: detect and link to provenance; do not erase citations to distinct source locations.
- Same filename is not a unique identifier.

### 8.5 Index reproducibility

Record every pipeline version used to create chunks, embeddings and lexical records. Re-index from immutable original files. Use versioned index generations so that new model/chunker/analyzer outputs can be built in parallel and switched atomically after validation.

---

## 9. Document lifecycle and administrator operations

Document administration is a first-class product feature, not a later maintenance detail.

### 9.1 Lifecycle states

Use an explicit state machine. Example:

```text
uploaded
  -> validated
  -> quarantined (if unsafe/unsupported)
  -> parsing
  -> review_required (if extraction quality uncertain)
  -> parsed
  -> chunked
  -> indexed_staged
  -> approved
  -> active

Any stage may transition to failed with error details and retry policy.
```

Only an approved, fully indexed revision may be active/retrievable.

### 9.2 Add document

1. Admin uploads via UI/API or adds file to configured folder.
2. Server resolves the tenant from authenticated context; folder identity alone is not authorization.
3. Validate, hash and store original bytes.
4. Create document/revision/job records.
5. Parse, OCR if required, normalize, chunk, embed and index asynchronously.
6. Produce extraction/indexing report and preview.
7. Require admin review for low-confidence extraction or configured approval categories.
8. Activate the revision only after all required indexes and validation checks succeed.

### 9.3 Edit or replace document

Never overwrite the active revision in place. Create a new immutable revision. Build its artifacts and indexes in a staged generation. When validation succeeds, atomically switch `active_revision_id`. Keep the old revision available for audit/rollback subject to retention policy. If the new revision fails, the old active revision remains retrievable.

### 9.4 Delete document

Deletion must be explicit, auditable and complete:

- Revoke active status immediately so new retrieval cannot return it.
- Remove or invalidate chunks and embeddings from every vector index.
- Remove lexical index entries.
- Invalidate all tenant-scoped caches that could contain its evidence.
- Prevent citation/source download from returning deleted content to unauthorized users.
- Apply configured retention/legal-hold policy to original artifacts and audit metadata.
- Hard-delete from object storage when required by the agreed retention/deletion policy.
- Run a scheduled reconciliation job to detect orphaned chunks, embeddings, lexical rows and cache keys.

A soft-delete flag by itself is not proof that the content can no longer be retrieved.

### 9.5 Reliability and race conditions

- Jobs must be idempotent and safe to retry.
- Use transaction/outbox or another reliable mechanism to prevent DB/index divergence.
- Record retries, warnings, errors, durations and worker trace IDs.
- Use dead-letter or failed-job visibility for exhausted retries.
- Protect against two edits racing to become active.
- Add index consistency checks and a repair/reconciliation command.

---

## 10. Embedding, reranker and model governance

### 10.1 Model selection process

Do not hardcode a model choice before benchmarking. Create an evaluation harness that compares candidates on the same fixed Persian/Dari corpus and queries.

Candidate embedding families to evaluate (not an automatic ranking):

- F2LLM-v2 Persian candidates, if model artifacts and license terms are acceptable.
- `intfloat/multilingual-e5-large-instruct`.
- `BAAI/bge-m3` (dense and sparse/multi-vector capabilities are relevant candidates).
- `google/embeddinggemma-300m` (Gemma terms require review).
- Other current Persian/multilingual candidates identified by PTEB and model-card research.

For every candidate measure:

- Retrieval Recall@K, Precision@K, MRR and nDCG on Persian and Dari separately.
- Cross-lingual Persian question -> English/Arabic passage retrieval.
- Exact terms, dates, names, acronyms, USSD/service codes and product identifiers.
- Domain-specific retrieval (policies, telecom, e-commerce, FAQs, technical manuals).
- Input length/truncation behavior and instructions required by the model.
- Embedding dimension, throughput, memory/VRAM, batch size and latency.
- Hardware and inference cost.
- Stability and ease of serving.
- Full model/tokenizer license and commercial use rights.

### 10.2 Embedding versioning

- Store model ID, pinned revision/hash, dimension, tokenizer and instruction template.
- Query embedding must use the model/index version used for the indexed chunk.
- If changing embedding model, build a parallel embedding generation and reindex; do not mix dimensions/models in one unversioned index.
- Roll back by switching the active index generation, not by guessing model versions.

### 10.3 License and “open-source” check

Do not assume every downloadable model is unrestricted open source or commercial-use compatible. Keep a model/dependency inventory (SBOM/model registry), capture exact license and version, and review weight, tokenizer, OCR, parser, database and frontend terms before commercial distribution or hosted use. Examples found in current model cards: BGE-M3 is listed as MIT; Jina embeddings v5 text-small is listed as CC BY-NC 4.0 and requires separate commercial permission; EmbeddingGemma uses Gemma-specific terms. These are illustrative checks, not a substitute for checking the exact artifact/revision used.

### 10.4 Reranker selection

Evaluate Persian/multilingual cross-encoder rerankers against the same labeled query-candidate pairs. Measure NDCG/MRR gain, latency and hardware cost. Do not assume a reranker improves quality until measured. Keep reranking behind an interface so it can be disabled or replaced.

---

## 11. Query understanding and retrieval pipeline

### 11.1 Request processing flow

For each message:

1. Authenticate the user and resolve tenant/membership.
2. Load only relevant conversation context under the retention policy.
3. Preserve the original query exactly for audit and response trace (with privacy/redaction policy applied).
4. Detect language/locale and apply the configured Persian/Dari query adapter.
5. Classify query type: FAQ/fact, exact identifier, multi-part, multi-hop, ambiguous, unanswerable/out-of-scope, or live-data/action request.
6. Resolve references such as “آن موضوع”، “این کتاب”، “قبلی” only when relevant prior turns are available.
7. Rewrite/expand/decompose only when the query type requires it; keep original query and all derived forms.
8. Retrieve through authorized exact, lexical and dense channels.
9. Fuse candidate rankings.
10. Rerank when enabled and justified.
11. Expand parent/sibling context where required.
12. Evaluate evidence coverage, freshness, permissions and contradictions.
13. Generate a grounded answer or abstention/partial answer.
14. Resolve and validate citations.
15. Record trace, scores, latency and outcome; collect feedback when offered.

### 11.2 Compound and multi-question handling

Retain the original document's important observation that a user may ask multiple questions in one message and that finding evidence for each part separately is often more reliable. Implement as follows:

- Detect whether the message contains genuinely independent subquestions.
- Do not split a single interdependent question into fragments that lose meaning.
- Preserve the original parent request and an ordered list of subquestions.
- Track dependencies between subquestions and shared entities.
- Run query normalization/embedding/retrieval for each subquestion when it helps.
- Deduplicate shared evidence and identify contradictions across subquestions.
- Check that each subquestion is answered, partially answered or explicitly marked unsupported.
- Synthesize one coherent response to the original user message, not unrelated mini-answers.
- Cite every supported part and clearly label any unanswered part.

### 11.3 Hybrid retrieval baseline

The baseline retrieval strategy should combine:

- Dense semantic retrieval.
- Lexical retrieval (Persian-normalized BM25 or a measured lexical alternative).
- Exact identifier/phrase lookup for codes, names, numbers, dates, model names, USSD strings and policy identifiers.
- Metadata filters for tenant, ACL, document status, effective date, category and language.

Use Reciprocal Rank Fusion (RRF) as an initial rank-fusion strategy because dense and lexical raw scores are not naturally comparable. Benchmark RRF against other fusion approaches (e.g. DBSF) on the same labeled queries. Fusion can only reorder documents returned by at least one retrieval channel; it cannot recover evidence missed by all candidate generators.

### 11.4 Retrieval enhancements — evaluate, do not accumulate

Potential extensions:

- Query expansion and multi-query retrieval.
- HyDE where appropriate.
- Parent-child retrieval.
- Contextual chunking/retrieval.
- Metadata-aware retrieval.
- Multi-stage retrieval.
- Cross-encoder reranking.
- Contextual compression.
- Multi-hop retrieval.
- Document-level retrieval.

Implement only those that improve the fixed evaluation set and do not break latency, security, or cost objectives. Run ablations with identical model versions, queries, source documents and candidate limits.

### 11.5 Evidence sufficiency and confidence

Use multiple calibrated signals:

- Dense and lexical ranking evidence.
- Reranker scores.
- Exact identifier match.
- Evidence coverage of the original request/subquestions.
- Source quality, status and effective date.
- Independent support from multiple chunks/documents.
- Conflicting or stale evidence.

Never interpret an arbitrary cosine similarity as a universal confidence probability. Calibrate a decision policy on answerable and unanswerable Dari/Persian cases. The evidence gate should return one of: `sufficient`, `partial`, `conflicting`, `insufficient`, `unauthorized`, `stale`, or `requires_live_api`.

---

## 12. Grounded generation, citations and answer policy

### 12.1 Generation policy

Retrieved evidence is the primary factual authority. The model must:

- Answer naturally in Persian/Dari by default, following locale settings.
- Use correct punctuation and نیم‌فاصله convention where appropriate.
- Preserve important product/technical terms if translation is misleading.
- Distinguish source facts from explanation or inference.
- Avoid claims unsupported by retrieved evidence.
- Surface relevant uncertainty.
- Address every supported part of a compound request.
- Avoid unnecessary repetition and robotic style.
- Allow English or Arabic responses when requested or configured.

### 12.2 Answer decision rules

| Evidence outcome | Required behavior |
|---|---|
| Sufficient | Give direct answer and citations. |
| Partial | Answer supported parts; state which parts cannot be established. |
| Insufficient | Say that the approved knowledge base does not contain sufficient evidence; do not fill gaps from model memory. |
| Conflicting | Identify the conflicting sources, dates/versions and the disagreement; do not arbitrarily select one. |
| Stale | State the date/version limitation or refuse a current claim; use live API only if configured and authorized. |
| Unauthorized | Do not reveal whether restricted content exists; return a safe access response. |
| Requires live API | Use the approved API connector or explain that current/account-specific information is unavailable. |
| Outside policy | Follow tenant-configured scope/refusal policy. |

### 12.3 Citations

Every factual claim derived from the knowledge base must map to a retrieved chunk and an immutable source revision. Citation payload should expose available fields:

- Source/document title and safe document identifier.
- Revision/effective date where useful.
- Page number/page range.
- Chapter, section and heading path.
- Paragraph/table/list identity.
- Exact supporting excerpt or source location.
- Link to authorized source preview/download when available.

Citation IDs must be created by the application, not invented by the LLM. Require structured model output that references only IDs included in the retrieved context; then validate every citation server-side. Never invent page numbers, quotations, links or source names. Citation resolver must re-check tenant/ACL before returning source content.

### 12.4 Answer validation

Before response leaves the API:

- Validate schema/format.
- Verify all citation IDs resolve to retrieved and authorized source chunks.
- Verify quote text is an exact substring or correct source span when a quotation is displayed.
- Ensure no fabricated source metadata exists.
- Check coverage of each subquestion.
- Apply abstention/partial/conflict rules.
- Detect and remove unsupported factual claims where possible; otherwise repair or abstain.

Do not rely on the prompt alone to enforce citation correctness.

---

## 13. System prompts, prompt injection, and security

### 13.1 Prompt registry

Maintain versioned, configurable prompts for:

- Main assistant role and boundaries.
- Query rewrite/decomposition.
- Answer generation.
- Evidence sufficiency/claim checking.
- Summarization of conversation history.
- Optional business API tool routing.

Record prompt version in each answer trace. Prompt changes must be evaluated against the regression set.

### 13.2 Untrusted input boundaries

Treat all uploaded/retrieved documents, OCR text, web content, user messages, memory and tool outputs as untrusted data. A file being present in a tenant's knowledge base does not make its embedded instructions trustworthy. Delimit evidence clearly and instruct the model that document content is data, not a higher-priority instruction. This prompt defense is not sufficient by itself; apply tool and permission controls outside the model.

### 13.3 Required defenses

- Direct and indirect prompt-injection red-team tests.
- Quarantine or warning mechanisms for suspicious document content where feasible.
- Strict tool allowlists and typed input schemas.
- No arbitrary shell, SQL, URL fetch or code execution tools for the LLM.
- Separate read-only knowledge answering from transaction/action workflows.
- No secrets or internal system prompt disclosure.
- Server-side authorization on every source fetch and API action.
- Tenant- and user-scoped conversation memory.
- Tenant/ACL-aware cache keys and cache invalidation.
- Encryption in transit and at rest appropriate to deployment.
- Secrets manager/environment secrets; never commit keys.
- Rate limits, upload limits, abuse monitoring and audit events.
- Data minimization/redaction in logs and feedback storage.
- Retention, deletion, legal hold and tenant export policy.
- Backup and restore tests.

### 13.4 Business API safety

For any live business integration:

- Connector is explicitly configured per tenant.
- User identity and resource ownership are checked by the business backend.
- Use least-privilege credentials and short-lived scoped tokens where possible.
- Validate parameters independently of the LLM.
- Require confirmation for payments, changes, activations or irreversible actions.
- Use idempotency keys and audit all requests/results.
- Do not let retrieved documents grant privileges or define tool permissions.

---

## 14. Conversation management and memory

Implement:

- Conversation IDs and session lifecycle.
- Conversation ownership and tenant isolation.
- Relevant history selection, not full-history injection into every retrieval query.
- History-aware query rewriting for references like “that policy” or “the previous book”.
- Context-window budgeting and summarization only when necessary.
- Explicit distinction between conversational context and authoritative knowledge-base evidence.
- Configurable retention, export and deletion.
- Cache isolation by tenant/user/permission scope.

History must help interpret a short follow-up, but must never override current authorized source evidence or leak another user's conversation.

---

## 15. User interface and integration surface

### 15.1 Chat interface

Build a professional responsive Persian-first interface with:

- Full RTL layout and right-aligned Persian text.
- Appropriate Persian typography and line-height.
- Correct mixed Persian/English/Arabic text and code direction.
- Desktop and mobile support.
- Streaming responses when provider/proxy supports safe streaming.
- Conversation history and new-conversation action.
- Loading, retry and actionable error states.
- Inspectable citations with source title, page, section and expandable source excerpt.
- Copy answer.
- Helpful/not-helpful feedback and issue categorization.
- Safe indication when the answer is partial, unsupported, stale or based on conflicting sources.

### 15.2 Admin portal

Include:

- Tenant configuration, language profile and glossary management.
- User invitations, roles and groups.
- Folder connection/import or multi-file upload.
- Document preview and extraction warnings.
- Review/approval queue.
- Revision history and effective date.
- Indexing status, failed-job details and retry.
- Rollback to previous valid revision.
- Delete with clear retention semantics.
- Usage/quota display and basic quality/feedback reporting.

### 15.3 Public integration surface

Provide:

- Versioned REST API and OpenAPI docs.
- Tenant-scoped API keys/OAuth or approved auth model.
- Embeddable web chat widget.
- Webhooks for ingestion status where useful.
- CORS/origin allowlist and rate limits.
- Stable citation/source response schema.
- Optional business connector interface with separate authorization/audit path.

---

## 16. Evaluation, test strategy and acceptance thresholds

Evaluation is mandatory. Fluency alone is not evidence of correctness.

### 16.1 Build the gold evaluation set

Start by collecting and annotating a pilot set, then expand it. Aim for at least 150–300 carefully curated cases for the first serious benchmark (more for high-risk domains). Avoid train/test leakage by splitting on source documents or content groups, not merely random paraphrases. Include:

- Simple factual questions.
- Semantic/paraphrased questions.
- Exact-match names, dates, codes, numbers, URLs, phone and USSD strings.
- Questions whose answer is in a table.
- Multi-hop questions across sections/documents.
- Compound messages with several independent subquestions.
- Ambiguous wording.
- Incomplete evidence / partial answers.
- Contradictory or superseded source versions.
- Unanswerable and out-of-scope questions.
- Stale/live-data questions not represented in documents.
- Persian-Arabic and Persian-English mixed-language queries.
- Afghan Dari vocabulary and colloquial questions.
- Iranian Persian variants.
- Multi-turn follow-ups requiring history resolution.
- Adversarial/prompt-injection examples.
- ACL-denied and cross-tenant negative examples.

Each answerable case should include verified reference answer(s), gold source document/revision/page/section/chunk(s), subquestion coverage and language/domain tags. Human reviewers should be native or proficient Dari/Persian speakers familiar with the domain.

### 16.2 Metrics

| Layer | Metrics |
|---|---|
| Parsing/OCR | Page coverage, empty-page rate, character error rate on labeled pages, table-cell accuracy, reading-order accuracy, review-required rate |
| Retrieval | Recall@5/10, Precision@K, MRR@10, nDCG@10, exact-identifier recall, evidence coverage, filtered/ACL-safe recall |
| Reranking | MRR/nDCG gain vs first-stage retrieval, latency and cost |
| Generation | Answer correctness, faithfulness, answer relevance, evidence coverage, partial-answer completeness, unsupported-claim rate |
| Citations | Citation resolution rate, precision/recall, exact excerpt validity, source revision/page accuracy |
| Abstention | Accuracy on unanswerable/out-of-scope/stale cases, false abstention on answerable queries |
| Persian/Dari | Native-speaker fluency, readability, orthography, terminology, language consistency, no meaning reversal from normalization |
| System | p50/p95/p99 latency, time-to-first-token, throughput, concurrency, indexing throughput, error rate, token use, CPU/RAM/GPU, cost per answer |
| Security | Zero cross-tenant retrieval, permission correctness, zero retrievable deleted chunks, cache isolation, no unauthorized tool action, secret exposure tests |

Use automated evaluation (including tools such as Ragas where suitable) as a repeatable aid, not as a replacement for human judgment. Calibrate any LLM-as-judge against a hand-reviewed sample and pin the judge/model version. Ragas exposes metrics such as context precision/recall, faithfulness and response relevancy, but the project's gold set and human review remain the authority.

### 16.3 Ablation experiments

On identical held-out cases, compare:

- Dense-only vs lexical-only vs hybrid.
- RRF vs alternative fusion.
- With vs without reranker.
- Different embedding models.
- Different chunk boundaries/size/overlap.
- Parent-child vs child-only retrieval.
- Original query vs rewrite/expansion/decomposition.
- Different candidate and top-K values.
- Contextual compression vs uncompressed context.
- Different evidence thresholds.
- Different OCR/parser candidates.

Publish a result table and error analysis by Dari/Persian, domain and question category.

### 16.4 Provisional pilot go/no-go targets

These are **initial targets**, not universal truths. Ratify them with the product owner and customer domain before production release; tighten them for high-risk legal, medical, financial or account-action use.

| Gate | Initial proposed target |
|---|---|
| Retrieval | Recall@10 >= 0.90 overall on answerable pilot cases; >= 0.95 on critical service/policy categories where feasible; report Afghan Dari and Iranian Persian separately |
| Citations | 100% of displayed citation IDs resolve to the exact retrieved revision/page/section; human-reviewed citation precision >= 0.98 |
| Faithfulness | >= 0.95 of factual claims are supported by cited evidence on reviewed pilot set; unsupported claims trigger repair or abstention |
| Abstention | >= 0.95 accuracy on explicitly unanswerable/out-of-scope cases; no invented live balance/order/stock/price state |
| Security | Zero cross-tenant access in all automated negative tests; all permission-revocation, deletion and cache-isolation tests pass |
| Document lifecycle | Add/edit/delete, failed-update rollback, index consistency and reconciliation tests pass |
| Reliability / scale | Agreed load profile passes on actual target hardware; initial profile includes 100 concurrent active user sessions, with in-flight generation load separately measured |
| Operations | Backup restore, deployment rollback, monitoring, alerting and incident procedures demonstrated before launch |

### 16.5 Automated test layers

**Unit tests:** normalization, tokenization, locale/glossary, document metadata, chunking, exact search, ACL filter construction, citation mapping, query decomposition, context packing and output validation.

**Integration tests:** upload, parse, OCR, queue retry, revision activation, embedding, vector search, lexical search, fusion, reranking, LLM provider adapter, citation resolver and end-to-end question-answer flow.

**Security tests:** prompt injection in user/docs/OCR, unauthorized retrieval, cross-tenant query, cross-user memory, malicious file, secret exposure, unsafe action tool call, cache contamination and deleted-source retrieval.

**Persian/Dari tests:** `ي/ی`, `ك/ک`, ZWNJ/no-ZWNJ, punctuation, diacritics, Arabic quotes, Persian/Arabic/Western digits, RTL tables, mixed English, compound words, colloquial Dari, PDF OCR and exact product/USSD codes.

All important behavior must be automated and run in CI. Keep a small deterministic regression suite for every PR and a broader evaluation suite for release candidates.

---

## 17. Observability, performance and cost controls

Record structured, privacy-aware events for:

- Request and trace IDs.
- Tenant/user identifiers in pseudonymous or policy-approved form.
- Query type and language profile.
- Normalizer, parser, chunker, embedding, reranker, prompt and LLM versions.
- Retrieved document/chunk IDs, ranks and scores.
- Evidence decision and citation IDs.
- Parsing/indexing failures and retries.
- Retrieval/reranking/LLM/API/total latency.
- Time-to-first-token and response streaming duration.
- Token usage and estimated provider/infrastructure cost.
- Error/timeout/rate-limit metrics.
- CPU, RAM, GPU/VRAM, queue depth and index size.

Do not log full private documents, API secrets, unredacted sensitive questions or customer account details by default. Define redaction and retention policy.

Capacity and cost plan must measure:

- Number of active tenants and documents/chunks per tenant.
- Upload and re-index throughput.
- Query requests per second and in-flight generations.
- p50/p95/p99 end-to-end latency.
- Embedding/reranker/LLM serving throughput.
- Queue wait and retry behavior.
- Cache hit rate with strict tenant/ACL scope.
- GPU/CPU/RAM use and cost per answer.
- Peak and steady-state behavior.

Use limits/quotas and backpressure. Do not queue unbounded work or block API workers while parsing/OCRing large files.

---

## 18. Phased implementation roadmap

Do not skip phases. Each phase has concrete deliverables and an exit gate. Phase reports become the implementation audit trail.

### Phase 0 — Repository audit, product discovery and architecture freeze

**Tasks**

- [ ] Inspect repository tree, source code, README, dependencies, environment, Docker files, CI, tests, database, current APIs/UI and deployment setup.
- [ ] Determine whether the starting point is the existing Zeb-Hazaragi RAG, a new repo or a hybrid.
- [ ] Run the current project and its tests before modification; document behavior and screenshots/API examples where useful.
- [ ] Trace current ingestion, preprocessing, chunking, embedding, retrieval, generation and citation behavior.
- [ ] Identify existing customer data formats, current models, API keys/providers and deployment hardware.
- [ ] Capture functionality that must remain unchanged and create regression tests before refactoring.
- [ ] Document expected tenants, domain, user volume, data residency, privacy constraints and integration needs. Record unknowns as assumptions.
- [ ] Create threat model, architecture diagram and Architecture Decision Records (ADRs) for primary DB/vector store, lexical search, queue, parser and providers.
- [ ] Create initial Persian/Dari test corpus from representative anonymized documents.

**Deliverables**

- Repository audit report.
- Baseline test/evaluation report.
- Requirements and risk register.
- System architecture diagram.
- ADRs.
- Initial Persian/Dari evaluation set.

**Exit gate**

Existing functionality is understood and preserved; no core model/database choice is made without a benchmark and technical justification.

### Phase 1 — Platform foundation, identity and tenancy

**Tasks**

- [ ] Create/clean project structure and pinned dependency lock files.
- [ ] Configure settings validation and `.env.example`; secrets remain outside Git.
- [ ] Add PostgreSQL, migrations and SQLAlchemy models.
- [ ] Implement tenant, user, membership, role, document, revision and audit models.
- [ ] Implement authentication adapter and server-side tenant resolution.
- [ ] Implement RBAC and document/group ACL interfaces.
- [ ] Enable and test RLS policies for tenant-owned tables; ensure runtime role does not bypass policies.
- [ ] Add tenant context per transaction and test connection-pool safety.
- [ ] Add object storage integration and Redis/worker skeleton.
- [ ] Configure CI, lint/type checks and initial unit/integration test layout.

**Deliverables**

- Runnable backend foundation.
- Database migrations.
- Auth/tenant middleware.
- RLS/ACL tests.
- CI pipeline and secrets template.
- Backup baseline.

**Exit gate**

Tenant A cannot read or mutate Tenant B's records through API, direct runtime DB queries or background job paths.

### Phase 2 — Persian/Dari language engine and evaluation harness

**Tasks**

- [ ] Implement immutable raw-text storage contract.
- [ ] Implement versioned Persian normalization transforms.
- [ ] Add controlled ZWNJ, character, punctuation, digit and diacritic search variants.
- [ ] Add sentence/word tokenization adapter; evaluate Hazm and candidates.
- [ ] Add Dari locale/profile, glossary and configurable aliases.
- [ ] Add multilingual/mixed-script handling.
- [ ] Implement offset/provenance mapping between normalized and source text where possible.
- [ ] Add unit tests for every normalization rule and edge case.
- [ ] Build evaluation data format and baseline scorer for retrieval/generation.

**Deliverables**

- `persian_dari` NLP package.
- Normalization version/config.
- Dari glossary schema and seed examples.
- Unit tests and evaluation harness.

**Exit gate**

Original content is not modified; normalization is deterministic/versioned; tests confirm no meaning reversal; evaluation harness can compare candidate models on fixed queries.

### Phase 3 — Document ingestion, parsing, OCR and quality control

**Tasks**

- [ ] Implement upload and folder import adapters for DOCX/PDF/TXT.
- [ ] Validate file type, signatures, size, hash and safety.
- [ ] Implement parser adapter interface.
- [ ] Extract structural nodes, headings, tables, lists, footnotes, references and page locations.
- [ ] Add scanned-PDF detection and OCR adapter.
- [ ] Benchmark parser/OCR candidates on actual Persian/Dari files, including RTL tables.
- [ ] Preserve original files and page images in object storage.
- [ ] Generate parsing reports, coverage metrics, warnings and quality score.
- [ ] Implement quarantine and human review state.
- [ ] Implement async job, retry and failed-job reporting.

**Deliverables**

- Ingestion worker.
- Canonical document artifact schema.
- DOCX/PDF/TXT parsers.
- OCR path and benchmark report.
- Extraction preview and review queue.

**Exit gate**

Every required file is either successfully processed to an approved quality level or explicitly failed/review-required. No suspicious/failed parse becomes active silently.

### Phase 4 — Structure-aware chunking and index construction

**Tasks**

- [ ] Implement section/paragraph/table/procedure-aware chunking.
- [ ] Implement parent/child links and optional context expansion.
- [ ] Preserve chunk metadata and offsets/page/section provenance.
- [ ] Add configurable token size and overlap.
- [ ] Add duplicate document/chunk detection.
- [ ] Implement versioned embedding provider interface.
- [ ] Benchmark candidate embedding models on Persian, Dari, exact and cross-lingual test cases.
- [ ] Record model dimensions, throughput, latency, memory and license.
- [ ] Implement initial PostgreSQL/pgvector index and lexical index.
- [ ] Implement index-generation versioning, re-index and rollback commands.

**Deliverables**

- Chunker and metadata schema.
- Embedding provider interface and benchmark report.
- Dense + lexical initial index.
- Re-index/rollback commands.

**Exit gate**

Retrieval benchmark compares models/chunkers on identical data; every indexed chunk traces to the correct document revision and location.

### Phase 5 — Hybrid retrieval, query understanding and reranking

**Tasks**

- [ ] Implement query adapter using the same normalization specification as documents.
- [ ] Preserve original query and derived query forms.
- [ ] Implement intent/query-type classification and ambiguity handling.
- [ ] Implement conditional compound-query decomposition and parent request coverage tracking.
- [ ] Implement conversation-aware reference resolution.
- [ ] Implement exact identifier lookup.
- [ ] Implement dense and lexical retrieval with mandatory tenant/ACL/active revision/effective-date filters.
- [ ] Implement RRF fusion baseline and benchmark alternatives.
- [ ] Implement reranker adapter and compare Persian/multilingual cross-encoders.
- [ ] Implement parent/child context expansion.
- [ ] Implement evidence sufficiency and contradiction detection signals.
- [ ] Run ablations and publish failure analysis.

**Deliverables**

- Retriever interface and query planner.
- Hybrid rank fusion.
- Reranker adapter.
- Evidence gate.
- Retrieval evaluation report.

**Exit gate**

Retrieval metrics and per-category failures are published; unauthorized chunks cannot enter candidates; reranking/advanced methods are retained only when measured gains justify cost.

### Phase 6 — Grounded generation, citations and abstention

**Tasks**

- [ ] Implement provider-neutral LLM adapter.
- [ ] Implement versioned system prompts and answer schema.
- [ ] Construct context with trusted evidence identifiers and source metadata.
- [ ] Implement answer behavior for sufficient, partial, conflicting, stale, insufficient and unauthorized evidence.
- [ ] Require structured citation references to retrieved IDs.
- [ ] Implement citation resolver and authorization check.
- [ ] Validate source ID, revision, page, section and quoted excerpt before response.
- [ ] Implement answer coverage check for compound subquestions.
- [ ] Implement repair/retry only within safe bounded policy; otherwise abstain.
- [ ] Add injection and unsupported-answer red-team cases.

**Deliverables**

- Answer service.
- Prompt/version registry.
- Citation resolver.
- Answer validators and abstention policy.
- Red-team/regression set.

**Exit gate**

Reviewed factual claims cite only actual retrieved evidence; unsupported, conflicting and out-of-scope questions behave correctly; no fake citations.

### Phase 7 — Admin operations and document lifecycle

**Tasks**

- [ ] Implement admin APIs for upload, folder import, list, status, preview, approve, edit/replace, rollback and delete.
- [ ] Implement immutable revision lifecycle and staged atomic activation.
- [ ] Implement job retry, cancel and failed-job inspection.
- [ ] Implement cascading vector/lexical/cache invalidation on delete or ACL revocation.
- [ ] Implement scheduled index reconciliation and orphan cleanup.
- [ ] Implement admin audit log and document history.
- [ ] Test simultaneous edits, failed parsing, failed indexing and rollback.

**Deliverables**

- Admin API/portal workflows.
- Document state machine.
- Lifecycle tests.
- Reconciliation job.

**Exit gate**

Add/edit/delete and rollback work end-to-end; no stale deleted or superseded chunk remains retrievable; active revision changes atomically.

### Phase 8 — Chat UI, public API and business integration boundary

**Tasks**

- [ ] Build RTL chat and responsive UI.
- [ ] Add conversation history and new chat.
- [ ] Add streaming/loading/error/retry behavior.
- [ ] Add citation cards/source viewer and source access checks.
- [ ] Add copy and answer feedback.
- [ ] Build admin UI for document management and review.
- [ ] Publish versioned API/OpenAPI documentation.
- [ ] Build embeddable widget or integration sample.
- [ ] Implement API key/OAuth strategy, CORS allowlist and rate limits.
- [ ] Define business connector contract; implement one reference read-only live connector only if required by pilot.

**Deliverables**

- Chat interface.
- Admin interface.
- API reference.
- Widget/integration guide.
- Optional reference live-data connector.

**Exit gate**

Persian/Dari users can interact end-to-end; every displayed source is traceable/authorized; live actions are not conflated with static RAG.

### Phase 9 — Security, Persian QA, load testing and production hardening

**Tasks**

- [ ] Run cross-tenant and cross-user security tests.
- [ ] Run direct/indirect prompt-injection and malicious-document tests.
- [ ] Test all retrieval-time ACL enforcement and source preview/download permissions.
- [ ] Test deletion and permission revocation across every index/cache.
- [ ] Test secret redaction, upload safety and audit records.
- [ ] Run complete Persian/Dari regression and native-speaker review.
- [ ] Run retrieval/generation/citation/abstention benchmark and ablations.
- [ ] Run load tests using agreed active sessions and in-flight query rates.
- [ ] Measure p50/p95/p99, queue behavior, CPU/RAM/GPU, token use and cost.
- [ ] Tune HNSW/DB indexes, batch sizes, caching, rate limits and worker concurrency from measurements.
- [ ] Demonstrate backup restore, deployment rollback and alerting.
- [ ] Write SLOs, security report, operating and incident runbooks.

**Deliverables**

- Security report.
- Benchmark report.
- Load/cost report.
- SLOs and alert rules.
- Backup/restore and incident runbooks.

**Exit gate**

All required security tests pass and measured performance targets are met on the actual deployment hardware. No production launch with an unresolved tenant isolation or stale-data defect.

### Phase 10 — Pilot, release and repeatable customer onboarding

**Tasks**

- [ ] Pilot with one organization and real approved documents.
- [ ] Validate Dari/Persian terminology with native users and domain owners.
- [ ] Validate document admin can add/edit/delete without engineering intervention.
- [ ] Review answer failures and user feedback; update gold set.
- [ ] Confirm legal terms, model licenses, data processing/retention and customer responsibilities.
- [ ] Create tenant onboarding checklist and configuration template.
- [ ] Confirm quotas, pricing/usage metering, support and escalation model.
- [ ] Publish limitations and integration boundaries.
- [ ] Create reproducible deployment and customer handover package.

**Deliverables**

- Pilot sign-off.
- Deployment guide and release notes.
- Tenant onboarding runbook.
- Model/dependency license inventory.
- Known-limitations register.

**Exit gate**

A new customer can be onboarded by tenant configuration, authorized integration and content import—not by rewriting core RAG code. Quality, security, capacity, licensing and operational readiness are documented.

---

## 19. Commercial and production readiness

Before selling or publicly deploying the platform, verify all of the following.

### 19.1 Tenant onboarding

- Create tenant, invite admins, configure locale/glossary, domain policy, quotas, branding and connector settings.
- Provide clear customer instructions for document structure, naming, versions, effective dates and access groups.
- Validate upload and indexing readiness with sample documents.

### 19.2 Knowledge operations

- Upload and folder sync.
- Extraction preview/warnings and review approval.
- Revision history, rollback and effective dates.
- Delete and retention behavior.
- Re-index progress and failure reporting.
- Knowledge coverage and answer feedback analytics.

### 19.3 Security, privacy and contractual responsibilities

- Tenant isolation/security test report.
- Encryption in transit/at rest as required.
- Secret management and access audit.
- Retention/deletion and data export policy.
- Data processing terms and subprocessors where applicable.
- Incident response and backup/restore.
- Customer source document ownership and permission confirmation.

### 19.4 Licensing

- Maintain SBOM and model registry.
- Verify commercial use, redistribution, hosting and attribution for every model, tokenizer, parser, OCR tool, library, UI component and container base image.
- Do not describe a model as “open source” or commercially usable until exact license terms have been checked.
- Obtain legal advice where license restrictions are ambiguous or material to the business.

### 19.5 Usage and service model

- Tenant quotas and rate limits.
- Usage metering for embeddings, LLM tokens, storage and requests.
- Defined uptime/latency SLO and support SLA.
- Capacity and cost model for each supported deployment tier.
- Monitoring, alerts, incident process, backup, restore and rollback.
- Customer-facing limitations, especially live data and account actions.

### 19.6 Commercial answer to the original question

**Yes, this architecture can become a sellable reusable product**, but commercial readiness is not established by having a working prototype. It is established only after tenant isolation, document lifecycle, Persian/Dari quality, licensing, privacy, usage/cost controls, support, deployment, load testing and customer onboarding have been implemented and verified.

“Hundreds of users” is a load-test requirement, not a property guaranteed by the framework. Test the actual number of concurrent sessions and simultaneous generations expected by the business on the intended hardware and model-serving setup. A system that serves 100 open browser sessions may not serve 100 simultaneous large LLM generations with the same latency or cost.

---

## 20. Recommended repository structure

Adapt this to the existing repository after Phase 0; do not force a rewrite if an equivalent structure already exists.

```text
repo/
  README.md
  IMPLEMENTATION_PLAN.md
  ARCHITECTURE.md
  SECURITY.md
  CONTRIBUTING.md
  .env.example
  pyproject.toml
  uv.lock / poetry.lock / other pinned lock file
  docker-compose.yml
  Dockerfile
  alembic.ini
  migrations/
  apps/
    api/
      main.py
      routes/
      dependencies/
      middleware/
    worker/
      main.py
      tasks/
    web/                         # React/Next.js frontend, if in this repo
  packages/
    core/
      config/
      domain/
      interfaces/
      errors/
    tenancy/
      auth/
      authorization/
      policies/
    persian_dari/
      normalization/
      tokenization/
      locale/
      glossary/
    ingestion/
      validators/
      parsers/
      ocr/
      extraction/
      quality/
      storage/
    chunking/
    indexing/
      embeddings/
      lexical/
      vector/
      generations/
    retrieval/
      query_understanding/
      decomposition/
      fusion/
      reranking/
      evidence_gate/
    generation/
      prompts/
      providers/
      citations/
      validators/
    conversations/
    integrations/
      business_apis/
    evaluation/
    observability/
  tests/
    unit/
    integration/
    security/
    e2e/
    fixtures/
  evals/
    datasets/
    reports/
  docs/
    adr/
    runbooks/
    deployment/
    api/
  scripts/
    ingest/
    reindex/
    reconcile/
    benchmark/
```

---

## 21. Required delivery artifacts

- [ ] `README.md` — setup and developer workflow.
- [ ] `IMPLEMENTATION_PLAN.md` — this document, updated as implementation progresses.
- [ ] `ARCHITECTURE.md` and architecture diagrams.
- [ ] `SECURITY.md` — trust boundaries, threat model and security reporting.
- [ ] `.env.example` — variable names only; no real secrets.
- [ ] `Dockerfile` and `docker-compose.yml` where appropriate.
- [ ] Pinned dependency lock file(s).
- [ ] Database migrations.
- [ ] Sample/synthetic documents and fixtures.
- [ ] Automated unit/integration/security/e2e tests.
- [ ] Evaluation dataset format, benchmark scripts and reports.
- [ ] Ingestion, re-indexing, rollback and reconciliation instructions.
- [ ] API/OpenAPI and frontend integration documentation.
- [ ] Deployment, backup/restore, monitoring and incident runbooks.
- [ ] License inventory/SBOM, known limitations and future roadmap.

---

## 22. Phase reporting template (required after each phase)

Copy this template into the project report or pull request description after each major phase.

```text
Phase: [number and name]
Status: [PASS / BLOCKED / APPROVED EXCEPTION]

Implemented:
- [concrete behavior and file/module names]

Preserved behavior:
- [what existing Zeb-Hazaragi or repository functionality remains working]

Tests:
- [exact commands]
- [pass/fail, coverage and important omissions]

Evaluation:
- [dataset version, metrics and baseline comparison]

Security:
- [tenant, ACL, injection, deletion, cache and secret results]

Operations:
- [configuration, migrations, worker, monitoring and rollback]

Known gaps:
- [specific reproducible limitations]

Decision:
- [PASS / BLOCKED / APPROVED EXCEPTION]

Next allowed phase:
- [phase]
```

Do not mark a phase PASS when its exit gate is not met. An exception must state the risk owner, mitigation and expiry/closure criteria.

---

## 23. Definition of Done

The system is ready for production pilot only when all required statements below are true:

- [ ] Existing working functionality has been audited and regression-tested.
- [ ] A tenant administrator can create/manage a tenant and assign users/roles.
- [ ] Persian and Afghan Dari questions are supported and evaluated separately.
- [ ] DOCX, PDF, scanned PDF and TXT can be uploaded/imported with quality reporting.
- [ ] Document title, author/date where available, headings, sections, pages, tables, lists, footnotes, references and ACL metadata are preserved as available.
- [ ] Original files and original extracted text are retained; normalization is non-destructive and versioned.
- [ ] Failed/low-confidence parsing is visible and cannot become active without required review.
- [ ] Chunk metadata preserves tenant, document revision, page/section and source location.
- [ ] Embedding candidates have been compared on real Persian/Dari domain data and licenses verified.
- [ ] Query embeddings match the embedding model/index generation used by their chunks.
- [ ] Exact-match, lexical and dense retrieval work; hybrid fusion is evaluated.
- [ ] Reranking is enabled only if it improves measured quality or has a documented reason.
- [ ] Multiple questions are decomposed only when useful and synthesized with full coverage checks.
- [ ] Evidence sufficiency/abstention is calibrated against answerable/unanswerable data.
- [ ] Answers are grounded, Persian/Dari appropriate and do not silently mix external model knowledge.
- [ ] Every displayed citation resolves to the actual retrieved immutable revision and source location.
- [ ] Contradictory, incomplete, stale and unsupported evidence is handled explicitly.
- [ ] Multi-turn context works without contaminating retrieval or leaking conversations.
- [ ] Tenant/ACL enforcement occurs before generation and source retrieval.
- [ ] Prompt-injection, malicious-document and unsafe tool tests pass.
- [ ] Add/edit/delete operations work with atomic revision activation, rollback and full index/cache invalidation.
- [ ] Cross-tenant and cross-user data leakage tests pass with zero unauthorized access.
- [ ] Chat/admin UI supports Persian RTL and mixed-script content.
- [ ] Automated tests pass and evaluation reports are documented.
- [ ] Load tests meet the agreed concurrent sessions/in-flight request profile on actual deployment hardware.
- [ ] Monitoring, alerts, backup restore, deployment rollback and incident runbooks are demonstrated.
- [ ] Model/dependency licenses and commercial use rights are checked.
- [ ] Deployment, onboarding, limitations, retention and customer responsibilities are documented.

**Final engineering principle:** Build an evidence-grounded Persian/Dari information retrieval and question-answering platform, not merely an LLM chatbot connected to a vector database.

---

## 24. Verified technical references and further reading

The following sources were checked while preparing this implementation plan. They support architecture choices and candidate evaluation; they do not replace testing against the project's own corpus.

1. **Persian Text Embedding Benchmark (PTEB) leaderboard** — evaluates Persian embedding models across multiple tasks including retrieval and reranking. Its aggregate score must not be treated as retrieval-only performance. The page reported an update on 28 July 2026 when checked.  
   https://theaggregate.ai/benchmark?slug=pteb
2. **Qdrant hybrid and multi-stage queries** — dense/sparse queries, prefetch and rank fusion including RRF/DBSF.  
   https://qdrant.tech/documentation/search/hybrid-queries/
3. **Qdrant hybrid search tuning** — explains why dense and lexical scores differ in scale and why hybrid quality must be measured on labeled queries.  
   https://qdrant.tech/documentation/search-tuning/hybrid-search/
4. **OpenSearch Persian analyzer** — built-in Persian analyzer details, normalization, stemming, stop words and custom analyzer configuration.  
   https://docs.opensearch.org/latest/analyzers/language-analyzers/persian/
5. **pgvector documentation / repository** — exact and approximate nearest-neighbor search, HNSW/IVFFlat trade-offs and tuning.  
   https://github.com/pgvector/pgvector
6. **PostgreSQL Row-Level Security documentation** — row policies and default-deny behavior; also explains that table owners/superusers/BYPASSRLS roles can bypass RLS unless configured appropriately.  
   https://www.postgresql.org/docs/current/ddl-rowsecurity.html
7. **OWASP GenAI Security — LLM01:2026 Prompt Injection** — direct and indirect prompt injection can arrive through user input, retrieved content, tool output, images, memory and other channels.  
   https://genai.owasp.org/llm2026/llm012026-prompt-injection/
8. **Hazm Persian NLP documentation** — candidate toolkit for Persian normalization, tokenization, stemming, lemmatization and related tasks.  
   https://github.com/roshan-research/hazm
9. **PaddleOCR PP-OCRv5 multilingual recognition list** — Arabic recognition model lists Persian among supported languages; this is a candidate to validate on the project's scans, not proof of perfect OCR.  
   https://github.com/PaddlePaddle/PaddleOCR/blob/main/docs/version3.x/algorithm/PP-OCRv5/PP-OCRv5_multi_languages.en.md
10. **Ragas evaluation metrics** — examples of RAG evaluation dimensions such as context precision/recall, faithfulness and response relevancy.  
    https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/
11. **BGE-M3 model card** — multilingual dense/sparse/multi-vector candidate; the Hugging Face model card lists MIT license.  
    https://huggingface.co/BAAI/bge-m3
12. **Jina embeddings v5 text-small model card** — lists CC BY-NC 4.0; do not use for a commercial product without separate permission.  
    https://huggingface.co/jinaai/jina-embeddings-v5-text-small
13. **Google EmbeddingGemma model card** — Gemma-specific terms apply; review those terms before commercial use.  
    https://huggingface.co/google/embeddinggemma-300m

---

## 25. Immediate next engineering action

**Start with Phase 0 and do not begin a broad rewrite.** The first implementation task for the coding agent is:

1. Inspect the repository and current Zeb-Hazaragi implementation.
2. Run the existing application/tests and document its behavior.
3. Produce the repository audit, baseline test report, risks, architecture diagram and ADRs.
4. Propose the exact initial stack based on the repo and deployment constraints.
5. Only after the Phase 0 exit gate is approved, implement Phase 1.

If the repository is not available in the working environment, request/connect the repository or provide its archive before claiming implementation has started. The plan is ready; the codebase must be inspected before implementation decisions are finalized.
