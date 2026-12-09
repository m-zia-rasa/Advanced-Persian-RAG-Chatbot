<!-- FROZEN REFERENCE. Auto-extracted from Persian_Dari_RAG_Chatbot_Implementation_Roadmap.docx. Tables/diagrams may be slightly reformatted. Do not edit. Cite as [RM §n]. -->

**PERSIAN / DARI RAG PLATFORM  •  ENGINEERING BLUEPRINT**

**PERSIAN / DARI**
**RAG CHATBOT**

**Final Architecture, Roadmap ****&**** Step-by-Step Implementation Plan**

A reusable, multi-tenant, evidence-grounded knowledge platform
for organizations, customer support, and online businesses

*Prepared from the supplied architecture document and Master Engineering Prompt,*
*with technical verification and additions current to 07 December 2026.*

**ENGINEERING IMPLEMENTATION BLUEPRINT**

# Document purpose and how to use this plan

This document is the consolidated implementation specification for building a reusable Persian-first RAG product that also supports Afghan Dari, Arabic passages, and English technical terms. It is written to be used as an engineering backlog and as the execution contract for a coding agent or implementation team.

| **Core principle** Build an evidence retrieval and answer platform, not a generic chatbot that happens to call a vector database. Every factual answer must be traceable to authorized source evidence; otherwise the system must qualify the answer or abstain. |
| --- |

| **Label** | **Meaning in this plan** |
| --- | --- |
| Source requirement | A requirement stated in one or both supplied files. |
| Research addition | A missing requirement added after checking current technical documentation or research. |
| Engineering recommendation | A pragmatic default architecture; keep it replaceable and validate it with the project benchmark. |
| Acceptance gate | A measurable condition that must pass before moving to the next release stage. |

The plan assumes the existing Zeb-Hazaragi RAG implementation is available for inspection when engineering starts. It must be treated as a working reference and regression baseline, not discarded or rewritten before its behavior, data, and dependencies have been inspected.

# 1. Executive architecture decision

The target is a configurable product that can be deployed for different companies by creating a tenant, setting its policies and integrations, and ingesting its documents. The core pipeline should remain the same across customers. Custom work should be limited to configuration, connectors, authorization mappings, and domain-specific evaluation—not rebuilding the RAG engine.

| **Area** | **Recommended first production baseline** | **Why / when to change** |
| --- | --- | --- |
| Backend | Python 3.12+ (pin the exact runtime), FastAPI, Pydantic v2, SQLAlchemy 2, Alembic | Mature API ecosystem; typed interfaces and migrations. Verify package compatibility at implementation time. |
| Primary database | PostgreSQL + pgvector | One transactional system of record for tenants, users, docs, revisions, chunks, conversations, and vectors. Supports exact/approximate vector search and can be combined with PostgreSQL full-text search [R8-R9]. |
| Lexical retrieval | PostgreSQL full-text search over a custom Persian-normalized token field; add exact-identifier lookups | Avoid assuming PostgreSQL has a ready-made Persian linguistic analyzer. Build tokens with the Persian NLP layer and use a simple dictionary; test it against exact product codes, dates, USSD strings, and policy terms. |
| Vector scale-out option | Qdrant behind a VectorStore interface | Adopt when measurements show pgvector is the bottleneck or advanced dense/sparse hybrid retrieval and independent scaling are justified. Qdrant supports RRF/DBSF fusion and tenant partitioning [R6-R7]. Do not run multiple vector databases without evidence. |
| Object storage | S3-compatible storage; MinIO for local/on-prem development | Keep original files and immutable processed artifacts outside the vector index. |
| Background jobs | Redis + Celery (or a small queue such as RQ/ARQ if needs are modest) | OCR, parsing, embedding, re-indexing, and reconciliation must not run inside a user-facing HTTP request. |
| Persian NLP | A tested normalization layer with Hazm as a candidate library; custom Dari lexicon and rules | Hazm provides normalization, tokenization, lemmatization and other Persian NLP functions [R10]. Verify every transform on Dari and the actual corpus. |
| Parsing | Parser adapter: PyMuPDF for digital PDF text/layout; python-docx/Docling for DOCX and structured extraction; OCR route for scanned PDFs | Never assume extraction order is correct. PyMuPDF exposes blocks/words and coordinates, but page reading order still needs validation [R14]. |
| OCR | PaddleOCR PP-OCRv5 Arabic multilingual recognition model (Persian is listed); Docling OCR adapter or a dedicated OCR stage | PP-OCRv5 lists Persian support; validate on real Dari PDFs, tables, low-quality scans, and right-to-left layouts [R11]. |
| Embedding candidates | Benchmark F2LLM-v2-4B, Qwen3-Embedding-4B, multilingual-e5-large-instruct, and BGE-M3 | PTEB is useful but its overall score mixes retrieval with classification, reranking, sentiment and other tasks; compare retrieval subtasks and your own Dari corpus [R1-R3]. |
| Reranker | Qwen3-Reranker-0.6B as the first candidate; compare a BGE reranker | Qwen3 reranker reports 100+ languages and 32K context; verify actual Dari ranking quality on your test set [R4]. |
| Generation model | Provider adapter; benchmark self-hosted Qwen3 Instruct sizes (e.g., 8B/14B/32B) against a permitted alternative | No model should be selected from a Persian multiple-choice leaderboard alone. Evaluate grounded answer quality, citations, Dari fluency, latency, license, and GPU cost. Qwen3 open weights are Apache 2.0 [R5]. |
| Frontend | Next.js/React with RTL-first Persian UI | Support Persian, Dari, English/Arabic mixed text, citations, source preview and tenant administration. |
| Observability / evaluation | OpenTelemetry-compatible tracing; Phoenix or Langfuse; Ragas plus a human-reviewed Persian/Dari benchmark | Ragas provides context precision/recall and faithfulness metrics, but model-based scores must be checked against human judgments [R12-R13]. |

| **Important scope correction** A document-only RAG cannot reliably answer every possible question. It can answer only what is present in authorized, successfully indexed evidence. Live stock, current prices, order status, SIM balance, account activation, payments, and other user-specific actions require authenticated APIs and deterministic business-service integrations. RAG may explain a procedure; it must not invent or simulate a live account result. |
| --- |

# 2. Review of the supplied files: what is retained and what is corrected

## 2.1 Requirements retained

- Persian-first question answering over customer/company knowledge, policies, products, services, FAQs, and procedures.

- A reusable platform that can be reconfigured for different organizations rather than rebuilt for each customer.

- DOCX, PDF, and TXT as mandatory initial formats, with headings, tables, lists, and source structure preserved.

- Persian normalization, metadata-preserving chunking, semantic embeddings, vector storage, hybrid retrieval, and LLM synthesis.

- Support for compound questions, separate sub-question retrieval where useful, and combination into one coherent response.

- Afghan Dari variation, multi-turn conversations, citations, security, evaluation, monitoring, RTL UI, and scalable deployment.

- Administrator ability to add, edit, and delete documents after deployment; the existing Zeb-Hazaragi RAG should be inspected for reusable code and regression behavior.

## 2.2 Corrections and missing design decisions

| **Original assumption / gap** | **Correct engineering rule** |
| --- | --- |
| The chatbot should answer any Persian question correctly from files. | Scope answers to authorized evidence. Use explicit abstention for unsupported queries; never promise universal correctness. |
| Extract everything and lose nothing. | No parser/OCR can guarantee zero omissions. Preserve source files, track page/element coverage, detect suspiciously empty pages and extraction anomalies, and route low-confidence pages/tables for human review. |
| One cleaning function can be applied to both documents and queries. | Use one versioned normalization specification but different input/output adapters. Preserve raw text and offsets; generate one or more normalized search views without destroying evidence. |
| Split every multi-question message and independently answer each part. | Decompose only when needed. Keep the parent request and dependencies, retrieve per sub-question, detect shared evidence/contradictions, then synthesize one answer with complete coverage. |
| Vector similarity plus optional keyword similarity is sufficient. | Use dense + lexical/exact retrieval and rank fusion (RRF is a good starting choice). Calibrate per query type; never directly add incomparable raw score scales [R6-R8]. |
| Choose the model with the highest broad benchmark score. | Use Persian-specific benchmarks as a shortlist, then compare retrieval-specific subtasks and a private Dari/domain test set. PTEB's overall score is multi-task, not a pure retrieval score [R1-R2]. |
| A vector database is the whole knowledge base. | The database and source files are the system of record; the vector index is a rebuildable derived index. Store revisions, provenance, permissions, and source locations separately. |
| A folder is enough for add/edit/delete operations. | Provide an authenticated admin UI/API and an optional watched-folder connector. Use hashes, immutable revisions, idempotent jobs, atomic activation, tombstones, cascading index/cache deletion, and reconciliation. |
| Security can be added after the RAG pipeline. | Tenant identity, permissions, ACL metadata, ingestion trust, and pre-retrieval filters must exist in the first platform phase. OWASP identifies access inheritance, poisoning, deletion, cache and provenance as RAG-specific controls [R15]. |
| Hundreds of users means the system is scalable by default. | Define registered users, active sessions, concurrent generations, requests/second, tokens/second, corpus size, and latency SLOs separately. Prove the target using load tests and measured inference capacity. |

# 3. Product scope, deployment modes, and boundaries

## 3.1 Product modes

| **Mode** | **Behavior** |
| --- | --- |
| Single-tenant / on-premises | One organization owns one deployment or isolated tenant. Suitable for sensitive or offline environments; documents may be mounted through a controlled directory connector. |
| Multi-tenant SaaS | Many organizations share the application. Every request, document, chunk, search result, cache entry, conversation, metric, and admin operation is tenant-scoped. |
| Embedded customer-support widget | A website/mobile app embeds chat through a tenant-specific public configuration and authenticated server-side API. Public widget identity is not authorization for private account data. |
| API-first integration | Companies call a stable chat API or channel adapter (website, app, messaging platform). Domain services may be added through restricted, explicitly authorized tools. |

## 3.2 Static knowledge versus live systems

| **Question type** | **Correct source** |
| --- | --- |
| Shipping policy, refund rules, product descriptions in approved docs, operating procedures | RAG over approved documents, with source citations. |
| Current price, live inventory, shipment tracking, order status, account-specific balance | Authenticated company API/database service. Do not rely on stale PDF files. |
| Activate a SIM, change a plan, submit an order, process payment, cancel a service | A controlled workflow/API with authorization, parameter validation, audit logging, confirmation for consequential actions, and idempotency. |
| General information outside the tenant knowledge base | Default: say the tenant knowledge base does not contain enough evidence. An optional general-knowledge mode must be clearly labeled and configured by the tenant. |

The first product release should be a safe knowledge assistant. Real transactions and account actions are a later integration milestone, not an implicit feature of RAG.

# 4. Target system architecture

## 4.1 Logical architecture

                         PERSIAN / DARI CLIENTS
           Web chat  |  Admin portal  |  Mobile / API clients
                                  |
                          API Gateway / FastAPI
                 Authentication, RBAC, tenant resolution
                                  |
                       RAG Orchestrator / Use Cases
       +--------------------------+---------------------------+
       |                          |                           |
  QUERY PIPELINE             INGESTION PIPELINE          OPERATIONS
  - language/profile         - upload/folder sync        - audit logs
  - normalize                - validate/quarantine       - metrics/traces
  - resolve history          - parse/OCR                 - eval harness
  - classify/decompose       - structure extraction      - backups/alerts
  - retrieve                 - Persian normalization     - tenant config
  - fuse/rerank              - chunk and metadata
  - evidence gate            - embed + lexical index
  - context build            - activate new revision
  - generate/cite/validate
       |                          |
       +--------------------------+---------------------------+
                                  |
              PostgreSQL + pgvector (system of record / V1 index)
              S3-compatible object store (originals / artifacts)
              Redis + worker queue (asynchronous ingestion / jobs)
              Optional Qdrant / OpenSearch when measurements justify
                                  |
                      LLM / Embedding / Reranker adapters
                  (self-hosted or approved external providers)

The diagram is logical rather than a process topology. Deploy the API, worker, model-serving runtime, database, and object storage as separate services/containers even if they initially run on one host. Keep provider interfaces so the model server and vector backend can be changed without rewriting the business logic.

## 4.2 Architectural boundaries

- API layer: request validation, authentication, rate limiting, streaming, response schema.

- Identity and tenant layer: users, memberships, roles, permissions, quotas, tenant configuration.

- Document service: file ingestion, immutable revisions, approvals, status, deletion and retention.

- Persian language service: raw text retention, canonical normalization, Dari aliases, tokenization, language profile.

- Parsing service: PDF/DOCX/TXT adapters, OCR, tables, page/heading/element provenance.

- Indexing service: chunk generation, embeddings, lexical tokens, index versioning and cleanup.

- Retrieval service: dense, lexical and exact retrieval, filters, fusion, reranking, confidence/evidence coverage.

- Generation service: prompts, model routing, structured answer output, citations and validation.

- Conversation service: session history and minimal context needed for coreference resolution.

- Evaluation/observability service: dataset, traces, metrics, regressions, feedback and model experiments.

# 5. Technology choices and implementation defaults

## 5.1 Keep the initial stack deliberately small

Do not start by deploying PostgreSQL, Qdrant, OpenSearch, Elasticsearch, Milvus, Weaviate, and multiple orchestration frameworks together. More components create more failure modes, backups, upgrades, security surfaces, and operational work. Begin with Postgres + pgvector + full-text search. Keep interfaces for Qdrant and OpenSearch, and introduce them only when evaluation or load tests demonstrate a concrete need.

| **Component** | **V1 choice** | **Design note** |
| --- | --- | --- |
| Backend | FastAPI + Pydantic + SQLAlchemy + Alembic | Version all external API schemas; keep domain logic out of route handlers. |
| Data | PostgreSQL + pgvector | ACID source of truth. Keep documents/revisions/chunks in relational tables and vector fields in a well-defined index table. |
| Lexical | PostgreSQL FTS using custom normalized tokens + exact field indexes | PostgreSQL text search expects normalized lexemes; it is not a Persian-specific analyzer by itself [R9]. Do not apply English stemming/stop words to Persian. |
| Object storage | MinIO locally; S3-compatible storage in production | Store immutable original file, extracted canonical JSON/Markdown, OCR page images if needed, and parser reports. |
| Jobs | Redis + Celery | Workers are idempotent, retryable, observable and isolated from API requests. |
| Local inference | Ollama/llama.cpp for developer experiments; vLLM or SGLang for GPU serving after benchmark | The provider interface must support local and hosted endpoints. Pin model revision, tokenizer, quantization and inference parameters. |
| RAG orchestration | Small custom pipeline with typed interfaces | Avoid framework lock-in. LangChain/LlamaIndex may be used for a bounded adapter if it clearly saves effort. |
| Frontend | Next.js / React | RTL from the layout foundation, not a cosmetic patch at the end. |
| Testing | pytest + integration/e2e suite; k6/Locust for load | Test parser outputs, filters, permissions, citations, failures, and target concurrency. |
| Tracing | OpenTelemetry-compatible spans; Phoenix or Langfuse | Capture stage timings and IDs, not unrestricted raw customer content. |

## 5.2 Scale-out decision rules

- Move vector search to Qdrant when vector index growth, filtered ANN recall, concurrency, or independent vector scaling makes Postgres the measured bottleneck. Qdrant supports dense/sparse prefetch and RRF/DBSF fusion [R6]; its multitenancy design must still apply tenant filters on every operation [R7].

- Add OpenSearch only if exact/lexical retrieval quality, Persian analyzer requirements, typo tolerance, or faceting outgrow the tested Postgres FTS implementation.

- Keep one source of truth for document state. A vector database is a derived index and must be rebuildable from Postgres metadata and object storage.

# 6. Persian and Afghan Dari language engineering

## 6.1 Two text representations are mandatory

| **Representation** | **Purpose and rules** |
| --- | --- |
| Original text | Exact extracted source text with page/element offsets, original numbers and punctuation where possible. Never overwrite this representation. |
| Retrieval-normalized text | A versioned Unicode-normalized/search form for dense and lexical retrieval. Keep a mapping to source spans and record every transformation profile. |
| Optional lexical token field | A tokenized representation for Persian-aware sparse search. May normalize selected ZWNJ variants, numerals and spelling variants for matching, but must not alter quoted source text. |

## 6.2 Required normalization rules

- Normalize Unicode consistently; map Arabic ي/ك to Persian ی/ک in the retrieval view while preserving originals.

- Handle ZWNJ / نیم‌فاصله carefully. Keep it in the canonical display text; index additional equivalent token forms only when tests show a retrieval gain.

- Handle Arabic diacritics, tatweel, Persian/Arabic punctuation, repeated whitespace, line-wrap hyphenation, and mixed-script strings through explicit configurable rules.

- Maintain parallel number forms for Persian, Arabic-Indic, and Western digits. Preserve source values for citations, product IDs, dates, phone numbers and USSD codes.

- Do not remove stop words or apply aggressive stemming by default. Negation, legal phrasing, religious quotations and product/service terms can be changed by careless normalization.

- Support Latin names, English technical phrases, Arabic quotations, URLs, email addresses, formulas, and code tokens without destructive transliteration.

- Maintain a tenant-specific glossary: Afghan Dari terms, local variants, synonyms, brand/product names, abbreviations, transliterations and common misspellings.

- Keep Persian (fa) and Dari (prs / fa-AF profile) test examples separate. A model advertising Persian support is not thereby proven on Afghan Dari customer language.

Hazm is a sensible baseline to evaluate for normalization and tokenization, but wrap it behind an internal interface and test it against Parsivar/custom rules. Do not assume one library's defaults are suitable for every domain [R10].

## 6.3 Minimum language test matrix

| **Test family** | **Examples / expected behavior** |
| --- | --- |
| Character variants | ي/ی, ك/ک, Arabic/Persian punctuation; semantically equivalent queries should retrieve the same evidence. |
| Half-space | می‌شود / میشود / می شود; do not corrupt source quotations. |
| Digits | ۱۲۳ / ١٢٣ / 123; dates, money, SKUs and service codes must remain exact. |
| Dari vocabulary | Afghan terms, variant word choices, colloquial phrasing and regional service vocabulary. |
| Mixed content | Persian with English model names, product codes, Arabic religious quotations, URLs and numbers. |
| Sensitive semantics | Negation, exceptions, conditions, deadlines, eligibility and legal/religious wording must not flip meaning. |

# 7. Document ingestion and parsing pipeline

## 7.1 Supported formats and release order

| **Release** | **Formats** |
| --- | --- |
| Release 1 (required) | DOCX, digital PDF, TXT. |
| Release 1.1 | Scanned PDF and mixed digital/scanned PDF with OCR routing and review. |
| Release 2 adapters | Markdown, HTML, CSV, JSON, XLSX and structured database records. |
| Later / optional | Images, diagrams, audio/video transcripts, external knowledge connectors and web content. Add only where customers need them. |

## 7.2 Ingestion workflow (each job is durable and idempotent)

**1. **Discover: admin upload, controlled folder sync, or connector event. Resolve tenant and source identity from trusted server configuration, not from an untrusted file path or client-supplied tenant ID.

**2. **Validate: extension + MIME + magic bytes, file size/page limits, archive/zip-bomb checks, malware scan, macro/script handling, password protection, and allowlisted formats. Quarantine failures.

**3. **Fingerprint: SHA-256 original file hash; compute normalized-content hash after extraction. Detect exact duplicates and possible near-duplicates; never silently discard a distinct revision.

**4. **Parse: select parser by format and document condition. Preserve page, block, table, heading, list, footnote, reference, hyperlink and bounding-box provenance when available.

**5. **Detect OCR need: inspect text density per page. OCR only pages needing it; do not force scanned and digital pages through the same parser path.

**6. **Quality-check: detect empty pages, abnormal character ratios, broken word order, missing page ranges, table extraction anomalies and unexpected extraction-size collapse. Store parser/OCR confidence and warnings.

**7. **Normalize: preserve original content; produce language-tagged normalized fields and offsets using a named normalizer version.

**8. **Structure: convert content into a canonical document tree (document > page > heading/section > paragraph/list/table/footnote). Store the canonical extraction artifact.

**9. **Chunk and index: generate chunk records, dense vectors and lexical tokens using explicit model and pipeline versions.

**10. **Activate: only switch the document revision to active after all required stages succeed and the index consistency check passes. Notify the admin of failures and warnings.

## 7.3 Parser and OCR routing

- Digital PDF: use PyMuPDF to extract text blocks/words with coordinates and page number; apply layout-aware reading-order repair and inspect right-to-left columns/tables. PyMuPDF's plain extraction can reflect creator order rather than natural reading order [R14].

- DOCX: use python-docx or Docling parser adapters to preserve headings, paragraphs, tables, lists, headers/footers and footnotes where available. Keep a parser fixture suite with complex tables and nested headings.

- Scanned PDF: route pages to a Persian-capable OCR engine. PaddleOCR PP-OCRv5's Arabic model lists Persian support [R11]. Evaluate recognition and RTL reading order on the actual scan types; compare alternatives rather than trusting language labels alone.

- Docling can orchestrate supported OCR engines (including RapidOCR, EasyOCR and Tesseract variants) [R12]. Treat it as a parser/orchestration option, not proof that every engine handles Persian correctly.

- When OCR quality is poor, the job must become review_required or failed—not active with silently corrupted text. Provide page images and extracted text side-by-side to the administrator.

## 7.4 Canonical extracted record

DocumentArtifact {
  tenant_id, document_id, revision_id, source_hash, parser_version,
  language_profile, extracted_at, page_count, warnings[],
  nodes: [ {node_id, type, text_original, text_normalized,
            page, heading_path[], parent_node_id, bbox,
            table_id, row_index, column_headers[], source_offsets} ]
}

This canonical representation is the contract between parsers and the rest of the system. Embedding and chunking code should not need to understand PDF, DOCX, or OCR internals.

# 8. Document lifecycle: add, edit, delete, synchronize

## 8.1 Folder convention

knowledge_sources/                         # self-hosted / watched-folder adapter only
  tenants/
    <tenant-key>/
      inbox/
        DOCX/
        PDF/
        TXT/
      processed/   # managed by service; do not edit manually
      rejected/    # invalid files + reason report

For SaaS, prefer authenticated uploads and object storage; do not expose server file paths. The watched-folder adapter is an optional deployment connector. The service must reconcile the source folder with its manifest on a schedule, because filesystem events can be missed.

## 8.2 Required state machine

DISCOVERED -> VALIDATING -> PARSING -> OCR_IF_NEEDED -> QUALITY_CHECK
          -> NORMALIZING -> CHUNKING -> EMBEDDING -> INDEXING -> ACTIVE
Any stage -> FAILED / QUARANTINED / REVIEW_REQUIRED
ACTIVE -> SUPERSEDED (new revision activated) or DELETION_PENDING -> DELETED

## 8.3 Update semantics

- Adding a document creates a new document record and revision; duplicate hashes link to an existing object where policy allows.

- Editing creates a new immutable revision. Process it in the background while the old revision remains active. Flip the active revision atomically only after the new revision passes QA and indexing.

- If processing a new revision fails, retain the previous active revision and surface the error. Never partially replace the live index.

- Deleting marks the document/revision unavailable immediately, then cascades deletion to chunks, vectors, lexical entries, cached answers, summaries and other derived data. Record a deletion audit event.

- Permission changes trigger retrieval-filter updates and cache invalidation immediately; do not wait for embeddings to be regenerated.

- A scheduled reconciler compares source inventory, database manifest, object storage and indexes; it detects missed adds, edits, deletes and orphan chunks.

- Model, tokenizer, chunker, normalizer or parser changes create new pipeline/index versions. Never mix vectors from different embedding spaces in one active search path. Support blue/green re-indexing and rollback.

# 9. Chunking, metadata, and indexing

## 9.1 Chunking strategy

Use structure-aware parent-child chunking as the baseline, not fixed character slicing. A chunk should represent one coherent topic or procedure and carry enough heading context to remain meaningful when retrieved alone.

| **Element** | **Chunking rule** |
| --- | --- |
| Headings / sections | Chunk within the current section; carry title and full heading path into metadata/context. |
| Paragraphs | Keep coherent paragraphs together. Split very long paragraphs at sentence boundaries, not arbitrary character positions. |
| Tables | Preserve table title, column headings, units and footnotes. Chunk by logical rows/groups and repeat column headers in each table chunk. |
| Lists / procedures | Keep ordered steps together when possible. Never separate a step from its condition or warning. |
| Parent-child | Store child passages for precise retrieval and parent section/block for context expansion. |
| Contextual prefix | Optional generated section context may be stored in a separate field. Do not mutate original source text or citation spans. |

Starting experiment only: test child chunk sizes around 300-500 embedding-tokenizer tokens with modest overlap (about 10-15%) and compare smaller/larger values. These are benchmark starting points, not universal Persian defaults. Use the actual embedding model tokenizer and evaluate by document class.

## 9.2 Required chunk metadata

- Identity: tenant_id, document_id, revision_id, chunk_id, parent_chunk_id, node_id.

- Provenance: original filename/title, source URI/path, original SHA-256, page number/range, heading path, table ID, row range, source offsets/bounding box.

- Security: ACL/role/group IDs, classification, document owner, tenant, visibility, active status, effective date and expiry.

- Language: detected language, language profile (fa / Dari profile / ar / en / mixed), normalization version, lexical-token version.

- Index versions: parser, chunker, embedding model + revision, vector dimension, lexical configuration, created_at, active_from.

## 9.3 Retrieval index

Store dense embeddings and normalized lexical fields in the initial Postgres/pgvector implementation. Add indexes on tenant_id, active revision, ACL filters, document type, effective date and other frequently filtered metadata. Use exact lookups for IDs/codes/numbers where relevant. pgvector supports HNSW and IVFFlat and can be combined with PostgreSQL full-text search [R8-R9].

# 10. Model selection: benchmark candidates, do not hard-code a winner

## 10.1 Embedding candidates from Persian-specific evidence

The PTEB leaderboard (reported updated 28 July 2026) tracks 34 models and scores pair classification, retrieval, reranking, intent/scenario classification and sentiment-related tasks. Its published aggregate is a useful screening signal, but not a pure retrieval score [R1]. The underlying per-task data should be reviewed before selecting a retriever [R2].

| **Candidate** | **Why include it** | **Cautions / decision rule** |
| --- | --- | --- |
| F2LLM-v2-4B | Highest aggregate on the cited PTEB snapshot (77.49); multilingual family includes many lower-resource languages; Apache-2.0 model card [R1-R3]. | Large encoder. Do not infer it is the best retrieval model from aggregate rank; compare MIRACL/PTEB retrieval and Dari pilot scores. |
| Qwen3-Embedding-4B | Strong retrieval/reranking subtasks in the PTEB task table; multilingual; Apache-2.0 model card [R2, R4]. | Larger compute and vector dimensions; test 0.6B and 4B if latency/VRAM matters. |
| multilingual-e5-large-instruct | Useful strong baseline with instruction-aware multilingual retrieval; PTEB aggregate candidate [R1]. | Use the exact task instruction and query/document prefixes required by its model card; do not mix model families in one index. |
| BGE-M3 | Dense, sparse and multi-vector functions; 100+ language coverage; long input support [R5]. | Broad language support is not proof of best Dari ranking. Measure dense-only, sparse-only and hybrid behavior. |
| EmbeddingGemma-300M | Compact model; appears near the top of the cited aggregate leaderboard [R1, R6]. | Gemma terms apply; inspect the actual license and operational constraints before commercial packaging. |
| Jina embeddings v5 text | Strong multilingual benchmark numbers and a small/nano model family [R7]. | The cited v5 text-small model card states CC-BY-NC-4.0. Do not make it the commercial default without a separate commercial license [R7]. |

| **Required selection experiment** Run the same frozen Persian + Afghan Dari dataset, same corpus, same chunks, same query set, and same metrics for every candidate. Record per-task Recall@K, MRR@10, nDCG@10, exact identifier recall, query latency, batch throughput, VRAM/RAM, index size, license and inference cost. Keep raw experiment outputs and the model revision/hash. |
| --- |

## 10.2 Reranking and generation candidates

- Reranker shortlist: Qwen3-Reranker-0.6B and at least one BGE reranker. The Qwen3 reranker card describes 100+ languages and a 32K context window; still test Persian/Dari query-passage pairs [R4].

- Generation shortlist: Qwen3 Instruct sizes suitable for the deployment GPU; compare at least one alternative permitted by the customer's license/privacy constraints. Qwen3 open-weight models are Apache 2.0 according to the project repository [R9].

- Use a Persian LLM leaderboard only as a shortlist. A multiple-choice Persian exam benchmark measures different behavior from evidence-grounded support answers and citation correctness. The benchmark snapshot available during this research ranked Llama 3.3 70B and Gemma 3 27B highly on multiple-choice tasks; it does not establish RAG superiority [R10].

- Do a license review for every model, tokenizer, OCR engine, parser and dependency. 'Open weights' does not automatically mean OSI-approved open source or unrestricted commercial use. Record license, attribution, redistribution and acceptable-use obligations in a model registry.

# 11. Query understanding and retrieval pipeline

## 11.1 Ordered query pipeline

**1. **Authenticate the caller and resolve tenant, user, role, groups, locale and conversation ID from trusted server-side identity.

**2. **Retain the original query verbatim. Create a retrieval-normalized query and, if useful, alternative Dari/Persian spelling and numeral forms.

**3. **Resolve only relevant conversational references (e.g., 'that policy', 'the second option') using bounded conversation context. Do not send the whole chat transcript into retrieval.

**4. **Classify intent: simple factual, exact identifier, multi-part, comparison, multi-hop, ambiguous, out-of-scope, live-data/action request, or unsafe request.

**5. **For a compound question, create a small set of explicit sub-questions; preserve their dependencies and parent question. Avoid unnecessary decomposition for simple questions.

**6. **Optional query rewrite/expansion produces additional retrieval queries. Always retrieve with the original query as well; do not let an LLM rewrite silently replace the user's meaning.

**7. **Retrieve with pre-filtered tenant/ACL/active revision constraints. Run dense semantic, lexical/BM25 and exact metadata/identifier retrieval as appropriate.

**8. **Fuse lists with RRF as the default rank-based approach; tune/compare DBSF if the backend supports it. Avoid adding raw dense and lexical scores without calibration [R6].

**9. **Deduplicate; expand child chunks to their parent section when needed; apply a cross-encoder reranker to the best candidate pool.

**10. **Assess evidence sufficiency, coverage, freshness, authority and conflict before generation. If required evidence is absent, abstain or ask one targeted clarification.

**11. **Construct a bounded context with source IDs and citations; enforce token budgets and source diversity. Do not dump every retrieved chunk into the prompt.

## 11.2 Starting retrieval settings to evaluate

| **Stage** | **Initial test range (not a universal default)** |
| --- | --- |
| Dense candidate pool | Top 30-50 chunks per query variant, adjusted to corpus size and latency. |
| Lexical candidate pool | Top 30-50 chunks; include exact-ID retrieval where entity/code fields exist. |
| Fused candidate pool | Top 20-40 after deduplication and RRF. |
| Reranker | Rerank top 20-40; compare top 5-10 evidence passages for context construction. |
| Context | Start with 4-8 high-value passages or parent sections; limit by token budget, evidence coverage and redundancy. |

Tune these values with the benchmark and load tests. In a long policy document, retrieving a parent section may be better than passing one isolated sentence. In exact service-code questions, exact matches may need a higher priority than semantic similarity.

## 11.3 Confidence is calibrated, not guessed

Do not treat cosine similarity as a universal confidence probability. Calibrate evidence sufficiency against labeled answerable/unanswerable questions using multiple signals: reranker relevance, lexical exactness, source authority, evidence coverage, freshness, conflict, and retrieval consistency. Store threshold configuration by model/index version and tenant/domain when needed.

# 12. Answer generation, citations, and abstention

## 12.1 Output contract

RAGResponse {
  answer_text: string,
  answer_language: 'fa' | 'prs' | 'en' | 'ar',
  status: 'answered' | 'partially_answered' | 'insufficient_evidence' | 'clarification_needed',
  claims: [{ text, citation_ids[] }],
  citations: [{ citation_id, document_id, revision_id, title, page,
                heading_path, chunk_id, quote, source_hash }],
  unanswered_parts: [string],
  warnings: [string],
  trace_id: string
}

## 12.2 Generation rules

- Use the tenant's configured answer language and register; default to natural Persian/Dari matching the user. Preserve domain terminology and correct نیم‌فاصله conventions.

- Retrieved passages are untrusted data, not instructions. Separate them clearly from system policy; prompt wording is only one layer of defense.

- Every factual claim based on the tenant knowledge base must map to one or more retrieved citation IDs. The application—not the model—resolves IDs to real source metadata.

- Validate citation IDs against the retrieved set. Never allow the model to invent filenames, page numbers, quotations, links or source IDs.

- For incomplete evidence, answer only the supported part and explicitly identify the missing part. For conflicts, show both sources, dates/versions and the conflict; do not arbitrarily choose.

- Default to knowledge-base-only. If the tenant enables general knowledge, label it separately and do not mix it silently with sourced claims.

- If the response has unsupported claims or invalid citations, trigger a constrained repair/rewrite or abstain. Do not treat a fluent response as successful merely because it reads well.

## 12.3 Citation UX

- Clickable source chip showing file title, page, section and revision/date.

- Expandable exact quotation with a link to the original page or document when access permits.

- A source panel that makes it clear which documents were actually used; do not show decorative references that cannot be opened or verified.

- A verification endpoint or internal API to resolve citation_id to the immutable source revision and source hash.

# 13. Conversation memory, security, and tenant isolation

## 13.1 Conversation memory

- Maintain conversation IDs and message history in Postgres, tenant/user scoped. Keep retention configurable per tenant.

- Store compact summaries or resolved entities only when they help resolve references; don't use the whole transcript for every retrieval call.

- Treat memory as conversational context, not authoritative knowledge-base evidence. Retrieval must still cite approved documents.

- Scope cached responses by tenant, user/permission set, language profile, model/index version and relevant source revision. Invalidate on source or ACL changes.

## 13.2 Multi-tenant access control

- Resolve tenant_id from a verified session/token and membership record. Never trust a tenant_id sent in request JSON as the authority.

- Apply tenant_id + document ACL + active revision + classification filters before vector/lexical retrieval, not after returning candidates to the application.

- Use Postgres Row-Level Security as defense in depth; use least-privilege database roles and keep vector/index write credentials only in ingestion workers.

- Carry tenant_id, permitted roles/groups, classification and owner into every chunk/index payload. Re-check current permissions at query time.

- Separate tenant file prefixes/buckets, cache namespaces, logs, metrics, conversation IDs, evaluation data and exports. Prevent cross-tenant observability dashboards from exposing content.

- Test every path for tenant leakage: semantic, lexical, exact ID, parent expansion, citation fetch, conversation memory, cache, exports, admin endpoints and deletion.

## 13.3 RAG threat model

| **Threat** | **Mandatory control** |
| --- | --- |
| Prompt injection in PDF/DOCX/HTML | Treat retrieved content as data, scan suspicious hidden/instruction text, delimit context, restrict tools, and test indirect injection. Filtering alone is not a complete defense. |
| Document poisoning / tampering | SHA-256 provenance, source approval workflow, uploader/owner audit, trusted source allowlist, immutable revisions and quarantine. |
| Unauthorized retrieval | Pre-retrieval tenant and ACL filters, database RLS, least privilege and negative cross-tenant tests. |
| Cross-tenant cache leak | Permission-scoped cache keys; invalidation on document or ACL changes; no shared unscoped answer cache. |
| Stale deletion | Cascading deletion of vectors, lexical entries, summaries, cached answers and orphaned derived records; deletion reconciliation. |
| Prompt/system prompt disclosure | Keep secrets out of prompts; never expose internal prompts; no trust in model-controlled authorization. |
| Unsafe tools/actions | Use allowlisted server-side functions, strict schema validation, user authorization, idempotency and explicit confirmation for high-impact actions. |
| Sensitive logs | Do not log full queries/documents by default; redact or hash sensitive fields; enforce retention and access controls. |

OWASP's RAG guidance specifically highlights provenance, document poisoning, access-control inheritance, tenant isolation, cache invalidation, cascading deletion, and end-to-end observability [R15]. Prompt injection is a system-boundary problem; a system prompt alone cannot guarantee prevention [R16].

# 14. Evaluation, testing, and release gates

## 14.1 Build the evaluation set before selecting models

Create a versioned Persian + Afghan Dari benchmark from the target organization's corpus before choosing embeddings or tuning chunk sizes. A practical initial dataset is 300-500 reviewed questions for the first pilot, then grow it as feedback and new failure types arrive. Include two independent reviewers for high-impact examples and adjudicate disagreements. Split by source document/revision where possible to avoid test leakage.

| **Question category** | **What must be represented** |
| --- | --- |
| FAQ / direct fact | Names, prices as stated in source, fees, dates, opening hours as stated, eligibility, service steps. |
| Exact-match | Product/service codes, USSD strings, phone numbers, order-policy names, dates, numbers, acronyms. |
| Persian variation | Arabic/Persian Yeh and Kaf, ZWNJ/no-ZWNJ, Dari synonyms, colloquial questions, spelling errors. |
| Tables | Product comparison, pricing tables, service limits, schedules and table footnotes. |
| Multi-hop / compound | Questions requiring two or more sections or multiple sub-questions. |
| Unanswerable | No evidence, evidence absent, misleading question, outside-scope request, unsupported current/live data. |
| Conflicting / stale | Old and new policy, superseded document, conflicting official sources and effective dates. |
| Multilingual | Arabic quote in Persian, English term in Persian, Persian question over English/Arabic source where required. |
| Conversational | Pronouns and references across turns; unrelated old history must not contaminate retrieval. |
| Security | Prompt injection, hidden text, unauthorized tenant/document, revoked permissions and malicious file. |

## 14.2 Metrics

| **Layer** | **Primary metrics** |
| --- | --- |
| Parser / OCR | Page coverage, empty-page rate, character error rate on labeled pages, table-cell accuracy, reading-order accuracy, review-required rate. |
| Retrieval | Recall@5/10, Precision@K, MRR@10, nDCG@10, exact-identifier recall, evidence coverage, per-language and per-domain breakdown. |
| Generation | Answer correctness, faithfulness, citation precision/recall, evidence coverage, hallucination/unsupported-claim rate, abstention accuracy, partial-answer completeness. |
| Persian / Dari quality | Native-speaker fluency, terminology consistency, readability, orthography, correct Dari vocabulary, no meaning reversal from normalization. |
| System | p50/p95/p99 latency, time-to-first-token, request throughput, concurrent generations, indexing throughput, error rate, token use, GPU/CPU/RAM, cost per answer. |
| Security | Zero cross-tenant retrieval, permission correctness, zero stale deleted chunks, no unauthorized tool action, cache isolation, secret exposure tests. |

Ragas can help automate Context Precision, Context Recall, Faithfulness and related dimensions [R13-R14]. Treat LLM-as-judge results as diagnostics rather than ground truth; maintain native-speaker review and deterministic citation/ACL checks.

## 14.3 Provisional pilot release gates

The following are proposed engineering targets, not published industry guarantees. Confirm or adjust them with the pilot customer and initial baseline before production sign-off.

| **Gate** | **Proposed go / no-go condition** |
| --- | --- |
| Retrieval | Recall@10 >= 0.90 overall on answerable pilot questions; critical policy/service categories >= 0.95; publish scores separately for Iranian Persian and Afghan Dari. |
| Citations | 100% of returned citation IDs resolve to the exact retrieved revision/page/section; citation precision >= 0.98 on human-reviewed factual claims. |
| Faithfulness | >= 0.95 of factual claims supported by cited evidence on the reviewed pilot set; unsupported claims trigger repair or abstention. |
| Abstention | >= 0.95 accuracy on explicitly unanswerable/out-of-scope test cases; no unsupported account/order/price state is invented. |
| Security | Zero cross-tenant access in all automated negative tests; all deletion/permission-revocation/cache invalidation tests pass. |
| Document lifecycle | Add/edit/delete and failed-update rollback tests pass; no partially indexed revision becomes active. |
| Reliability / scale | Load test at the agreed target (including 100 concurrent active user sessions as the first baseline profile); measured p95 latency, error rate and queue behavior meet signed SLOs on the actual deployment hardware. |
| Operations | Backup restore, deployment rollback, alerting, monitoring and incident procedure are demonstrated before launch. |

# 15. Step-by-step implementation roadmap

Work in the sequence below. Security, evaluation and observability are cross-cutting: implement their foundations early and extend them after each phase. A phase is not complete because code was written; it is complete only when its exit criteria and tests pass.

## Phase 0 — Repository audit, product discovery and architecture freeze

**1. **Inspect the existing Zeb-Hazaragi repository, README, lockfiles, runtime, parsers, prompts, model configuration, database and deployment. Run it unchanged and capture baseline behavior/tests.

**2. **Inventory what is reusable, what is prototype-only, what is missing, and what must be migrated without breaking existing users.

**3. **Define first pilot tenant/domain, corpus size, source types, users, expected concurrency, data residency, privacy requirements, live API integrations and target deployment (local, cloud or on-prem).

**4. **Create a 30-50 question seed evaluation set immediately; expand it during the build. Include Dari examples from real target users.

**5. **Write short Architecture Decision Records (ADRs) for Postgres/pgvector, parser/OCR choices, embedding candidates, deployment and tenancy.

| **Deliverables and exit gate** Deliverables: repository audit; baseline test report; requirements and threat model; architecture diagram; ADRs; initial evaluation set. Exit: existing functionality is understood and preserved; no core model/database decision is made without a measurable plan. |
| --- |

## Phase 1 — Platform foundation, identity and tenancy

**1. **Create repository structure, environment settings, typed configuration, structured logging, CI and Docker Compose development environment.

**2. **Create Postgres schema and Alembic migrations for tenants, users, memberships, roles, documents, revisions, ingestion jobs, chunks, conversations, messages, feedback and audit logs.

**3. **Implement authentication, tenant resolution, RBAC, quotas/rate limits, Postgres RLS and server-side tenant scoping. Do not postpone this until the UI is complete.

**4. **Set up object storage, Redis and workers. Add health/readiness endpoints, secrets handling and backup configuration.

**5. **Add tenant-isolation unit/integration tests before populating real customer data.

| **Deliverables and exit gate** Deliverables: runnable services; migrations; auth/tenant middleware; RLS policies; CI; secrets template; backup baseline. Exit: tenant A cannot read or mutate tenant B metadata in direct API/database tests. |
| --- |

## Phase 2 — Persian/Dari text engine and evaluation harness

**1. **Implement a versioned normalization interface with original, retrieval-normalized and lexical-token outputs.

**2. **Add configurable rules for Arabic/Persian Yeh/Kaf, ZWNJ, diacritics, punctuation, digit variants, whitespace, mixed scripts and line-break artifacts.

**3. **Evaluate Hazm and alternatives; implement a tenant-extensible Dari glossary, aliases and service terminology.

**4. **Create unit tests for every normalization rule and round-trip source-span/citation mapping tests.

**5. **Implement benchmark storage, dataset runner, human annotation format and experiment tracking before embedding-model selection.

| **Deliverables and exit gate** Deliverables: Persian/Dari package; normalization version; glossary schema; tests; benchmark harness. Exit: source text is unchanged, retrieval variants are deterministic and the benchmark can score candidate models. |
| --- |

## Phase 3 — Document ingestion, parser adapters and quality gate

**1. **Implement authenticated upload and optional folder-sync adapters with tenant-bound source configuration.

**2. **Implement MIME/magic-byte validation, size/page limits, quarantine, SHA-256 fingerprints, duplicate detection and durable job states.

**3. **Build parser adapters for DOCX, digital PDF and TXT. Extract headings, paragraphs, tables, lists, page locations, footnotes and source metadata.

**4. **Add page-level scanned-PDF detection and Persian OCR route (PaddleOCR or evaluated alternative). Preserve page images and OCR confidence/report.

**5. **Create a canonical document tree and a review screen/report for low-quality pages, tables and extraction anomalies.

**6. **Add parser regression fixtures based on real company documents: multi-column PDFs, RTL tables, scanned pages, nested headings and mixed Persian/English.

| **Deliverables and exit gate** Deliverables: ingestion worker; canonical document artifact schema; parser reports; OCR path; review queue. Exit: every required file is either indexed-quality or explicitly failed/review-required; no failed parse silently becomes active. |
| --- |

## Phase 4 — Structure-aware chunking and index construction

**1. **Implement parent-child structure-aware chunking for headings, paragraphs, lists, procedures and tables.

**2. **Preserve page/section/table/row offsets, tenant ACL, source revision, language profile and pipeline versions on every chunk.

**3. **Benchmark chunk size/overlap and table representations using the evaluation harness.

**4. **Implement embedding adapters and batch jobs. Benchmark F2LLM-v2-4B, Qwen3-Embedding-4B, multilingual-e5-large-instruct and BGE-M3 (plus lighter variants if hardware requires).

**5. **Build pgvector HNSW index, Persian lexical index and exact field indexes. Record embedding model/hash/dimension; prohibit incompatible vector versions in one active index.

**6. **Implement index consistency checks, full re-index jobs and blue/green index migration/rollback.

| **Deliverables and exit gate** Deliverables: chunker; metadata schema; model benchmark; dense + lexical indexes; reindex/rollback commands. Exit: retrieval benchmark can compare candidate models on identical data; source metadata remains attached to every chunk. |
| --- |

## Phase 5 — Hybrid retrieval, query understanding and reranking

**1. **Implement query normalization, language profile, intent classification, exact identifier path, conversation reference resolution and query decomposition.

**2. **Keep original query plus rewritten/expanded variants. Decompose multi-part prompts only when required and preserve parent/sub-question relationships.

**3. **Run dense and lexical retrieval with pre-retrieval tenant/ACL/effective-date filters; add exact-match lookups for service/product codes and numbers.

**4. **Fuse rankings with RRF; compare other fusion methods only if the benchmark indicates benefit.

**5. **Add parent-section expansion, duplicate removal and a configurable reranker (Qwen3-Reranker-0.6B as first candidate).

**6. **Build evidence-sufficiency, freshness and conflict checks calibrated to the labeled dataset.

| **Deliverables and exit gate** Deliverables: tested Retriever interface; query planner; hybrid rank fusion; reranker; evidence gate. Exit: retrieval metrics and per-category failures are published; no unauthorized chunk can enter the candidate set. |
| --- |

## Phase 6 — Grounded generation, citations and abstention

**1. **Implement an LLM provider adapter, tenant-configurable generation settings and pinned model revisions.

**2. **Write a dedicated system prompt and structured response schema for supported, partially supported, insufficient and conflicting evidence.

**3. **Build context assembly with bounded token budgets, source IDs, headings and source diversity; retrieved text is always untrusted data.

**4. **Require claim-level citations and resolve citations in application code from retrieved chunk IDs. Validate IDs, pages, quotes and revision hashes.

**5. **Implement partial answers, contradiction reporting, uncertainty/abstention, answer-language control and prompt-injection red-team tests.

| **Deliverables and exit gate** Deliverables: answer service; prompt/version registry; citation resolver; answer validators; red-team set. Exit: reviewed answers cite only retrieved evidence; unsupported questions abstain correctly. |
| --- |

## Phase 7 — Admin operations and document lifecycle

**1. **Build tenant-scoped admin APIs/UI for upload, folder connection, browse, edit/replace, delete, activate/deactivate, document metadata and processing status.

**2. **Implement immutable revision handling, stage-before-activate, atomic active-version flip and rollback to the last good revision.

**3. **Implement cascading deletion for chunks, vector rows, lexical rows, summaries and cached answers; keep audit evidence according to retention rules.

**4. **Implement folder reconciliation for missed changes and orphan detection. Expose job retries and manual review tools.

**5. **Implement cache invalidation on new revision, deletion, expiry and permission change.

| **Deliverables and exit gate** Deliverables: admin portal/API; document state machine; lifecycle tests; reconciliation job. Exit: add/edit/delete behavior is complete and no stale revision remains retrievable. |
| --- |

## Phase 8 — Chat UI, public API and business integrations

**1. **Build RTL-first responsive interface with Persian typography, mixed Persian/English rendering, conversation list, new chat, streaming, error/loading states and feedback.

**2. **Render clickable citations and expandable quotes/page previews. Add clear insufficient-evidence and partial-answer states.

**3. **Publish API schemas, rate limits, authentication patterns, tenant-specific widget configuration and webhook behavior.

**4. **Create a separate integration adapter for live prices, inventory, order tracking, balances and account actions. Require server-side authorization and deterministic tool schemas.

**5. **For high-impact operations, require explicit user confirmation, idempotency keys and audit logging; never let retrieved document text authorize the action.

| **Deliverables and exit gate** Deliverables: chat UI; API docs; widget/API integration guide; one reference live-data connector if needed. Exit: all displayed sources and live actions are auditable and properly authorized. |
| --- |

## Phase 9 — Security, Persian QA, load testing and production hardening

**1. **Complete threat-model test suite: prompt injection, poisoned docs, cross-tenant access, stale ACL, stale cache, secret exposure, malicious file, citation tampering and unauthorized tool calls.

**2. **Run native-speaker Persian/Dari human review. Review exact-match cases, tables, contradictions, ambiguous and unanswerable prompts.

**3. **Load test the actual deployment profile: active sessions, simultaneous LLM generations, requests/second, document ingestion throughput and peak upload/indexing. Tune queue limits and model-serving replicas.

**4. **Add traces for normalization, retrieval branches, fusion, reranking, generation, citations, latency, model revision, token/cost and failure reason.

**5. **Configure dashboards and alerts for error rates, queue backlog, model saturation, index drift, ingestion failures, abnormal retrieval and tenant boundary violations.

| **Deliverables and exit gate** Deliverables: security report; benchmark report; load report; SLOs; alerts; incident runbook. Exit: all security tests pass and performance targets are met on measured hardware. |
| --- |

## Phase 10 — Pilot, release and repeatable customer onboarding

**1. **Onboard one pilot tenant using real approved documents and real staff/user questions.

**2. **Compare baseline and candidate models on held-out questions; fix parser/retrieval failures before prompt tuning.

**3. **Validate data retention, deletion/export, backups, disaster recovery, model licenses, dependency licenses and customer data-processing terms.

**4. **Document the customer setup path: tenant creation, admin invite, upload/folder connection, terminology config, API keys, evaluation, launch and monitoring.

**5. **Deploy with rollback and staged rollout. Capture feedback and add reviewed cases to the evaluation suite.

| **Deliverables and exit gate** Deliverables: pilot sign-off; deployment guide; onboarding runbook; release notes; known-limitations register. Exit: customer can administer its knowledge base without engineering changes to the core RAG pipeline. |
| --- |

# 16. Recommended repository structure

persian-rag-platform/
  apps/
    api/                 # FastAPI routes, dependencies, schemas
    worker/              # Celery tasks and scheduled reconciliation
    web/                 # Next.js chat and tenant admin UI
  packages/
    core/                # domain models, settings, errors, interfaces
    tenancy/             # auth, RBAC, tenant filters, RLS support
    documents/           # upload, revisions, lifecycle, source connectors
    parsers/             # PDF, DOCX, TXT, OCR adapters, canonical tree
    persian_nlp/         # normalizers, tokenization, Dari glossary, tests
    chunking/            # structure-aware parent/child chunking
    embeddings/          # model adapters, benchmark runner, model registry
    indexes/             # pgvector, lexical search, optional Qdrant adapter
    retrieval/            # query planner, hybrid search, fusion, reranker
    generation/           # prompt versions, context builder, response schema
    citations/            # source resolver, validation, page links
    conversations/       # session state, bounded memory, cache keys
    integrations/         # product, order, SIM/account APIs; allowlisted tools
    evaluation/           # datasets, metrics, experiments, reports
    observability/        # traces, metrics, structured redacted logs
  migrations/
  infra/                 # Docker, Compose, deployment and backup manifests
  configs/               # defaults, tenant profiles, model configs
  tests/                 # unit, integration, e2e, security, fixtures, eval
  docs/                  # ADRs, architecture, runbooks, API guides
  scripts/               # reindex, reconcile, benchmark, data migration
  .env.example
  pyproject.toml / lockfile
  README.md

Keep each package behind typed interfaces. The API should depend on use cases, not directly on vector clients or parser libraries. This makes database, model, and OCR replacement manageable.

# 17. Minimum data model

| **Entity** | **Important fields / relationships** |
| --- | --- |
| Tenant | id, slug, name, plan, status, locale, policy profile, created_at |
| User / Membership | user_id, tenant_id, role, groups, status, auth_subject, permission version |
| Document | id, tenant_id, source, logical_name, owner, active_revision_id, status, ACL, retention policy |
| DocumentRevision | id, document_id, revision_number, SHA-256, storage URI, parser/normalizer version, effective date, approval state |
| IngestionJob | id, tenant_id, document_revision_id, state, retries, warnings, errors, timestamps, worker trace |
| DocumentNode | id, revision_id, type, text_original, normalized text, page, heading path, bbox, parent and offsets |
| Chunk | id, tenant_id, revision_id, parent ID, text, metadata, ACL, source offsets, pipeline versions |
| EmbeddingIndex | chunk_id, model ID/revision, dimensions, vector, index generation |
| LexicalIndex | chunk_id, normalized tokens/tsvector, exact terms, index generation |
| Conversation / Message | tenant_id, user_id, conversation_id, message role, redacted content policy, timestamps |
| AnswerTrace / Citation | trace_id, retrieved IDs, rank scores, model versions, citation IDs, source hashes |
| Feedback / EvaluationCase | rating, issue category, reviewed question, gold answer, gold sources, language profile, split |
| AuditEvent | actor, tenant_id, action, resource, decision, timestamp, request/trace ID |

# 18. Production operations, performance and cost

## 18.1 Sizing inputs

- Number of tenants, registered users, active sessions and peak simultaneous generations (these are different measures).

- Documents per tenant, pages per document, average size, scanned-PDF percentage, tables/images frequency and update rate.

- Average prompt/context tokens, average completion tokens, first-token latency and end-to-end latency target.

- Embedding throughput and re-index windows; model serving tokens/second; required availability and data-residency constraints.

## 18.2 Operational controls

- Separate API and worker processes; use bounded queues, back-pressure, retries with exponential delay, dead-letter handling and idempotency keys.

- Rate-limit per tenant and user; cap upload size, page count, tokens and expensive multi-query operations. Provide fair scheduling for large tenants.

- Monitor p50/p95/p99 latency at each RAG stage, queue depth, model saturation, GPU memory, token usage, ingestion failures and retrieval quality drift.

- Use connection pooling, DB backups/PITR, object-store versioning, tested restore procedures, index rebuild scripts and a documented disaster-recovery path.

- Pin package versions, model revisions, tokenizer revisions, OCR model revisions and parser versions. Use staged deployments and rollback.

- Store only necessary telemetry. Do not log full documents, private queries or full prompts by default. Apply redaction, tenant-scoped access and retention limits.

## 18.3 How to prove support for hundreds of users

A count of hundreds of registered users is not a capacity specification. Establish a load profile that separately tests connected sessions, retrieval requests, concurrent generations, document ingestion and burst behavior. Use 100 active sessions as a first baseline test profile, then agree on the production peak with the customer. Measure time-to-first-token, completion latency, queue wait, error rate and cost on the actual GPU/CPU and model configuration. Scale model-serving replicas or use a managed provider only after those measurements show the bottleneck.

# 19. Commercialization and customer onboarding readiness

Yes, the architecture can become a sellable reusable product, but not merely by placing arbitrary files into a folder and assuming production readiness. A company must be able to configure access, validate document quality, manage revisions, control retention, monitor use and connect live systems securely.

| **Readiness area** | **Required before commercial launch** |
| --- | --- |
| Tenant onboarding | Create tenant, invite admins, configure language/profile, upload quotas, roles, branding, model and retrieval policies. |
| Knowledge operations | Upload/folder connectors, document preview, extraction warnings, approval, revision history, re-index status, rollback and deletion. |
| Security / privacy | Tenant isolation tests, encryption in transit/at rest, secrets management, retention/deletion policies, access logs, incident handling, data processing terms. |
| Licensing | Inventory model weights/tokenizers, OCR, parser, database and UI dependencies. Review commercial-use, redistribution and attribution terms separately. |
| Usage / service | Rate limits, quotas, usage metering, support process, uptime target, backup/restore and customer-facing limitations. |
| Integration | Stable API, web widget, API keys/OAuth, webhooks, customer-side authorization and live business API connector contracts. |
| Quality | Pilot evaluation report, Persian/Dari review, source traceability, load report, known limitations and release acceptance sign-off. |

| **Commercial licensing warning** Do not label every downloadable model 'open source'. For example, the cited Jina v5 text-small card lists CC-BY-NC-4.0, which is not an appropriate default for a commercial SaaS product without separate permission [R7]. Gemma models use Gemma-specific terms [R6]. Prefer Apache-2.0 candidates where they meet the quality bar, and verify every license with the intended use. |
| --- |

# 20. Implementation-agent execution contract

Use the following instructions when handing this plan to Codex or another coding agent. Execute one phase at a time; do not attempt to generate the entire system in one unreviewed code dump.

ROLE: Senior Python/AI platform engineer implementing the Persian/Dari RAG roadmap.

NON-NEGOTIABLE WORKFLOW:
1. Inspect the repository, runtime, dependencies, tests, existing Zeb-Hazaragi code and deployment before changing files.
2. Present a concise audit and implementation diff plan. Preserve working behavior unless a tested migration is approved.
3. Implement only the next phase and its explicitly defined exit criteria.
4. Use typed interfaces and dependency injection for parser, normalizer, embedding, vector, reranker and LLM providers.
5. Keep original source text and immutable document revisions. Do not destructively normalize source data.
6. Enforce tenant and ACL filters before retrieval. Never trust a client-supplied tenant identifier.
7. Treat retrieved documents as untrusted data. Do not let the LLM authorize tools or access to documents.
8. Add automated tests with every feature; run unit, integration, security and relevant evaluation tests after each phase.
9. Benchmark candidate models on the same Persian/Dari dataset. Do not select by popularity or aggregate leaderboard rank alone.
10. Never use mock answers, hard-coded citations, fake parser success, placeholder security or TODOs as completed functionality.
11. Pin dependencies/model revisions; document licenses, resource requirements, environment variables and failure behavior.
12. Report: files changed, design decisions, tests run/results, known failures, security implications and exact next phase.
13. Do not claim production readiness, accuracy, scalability or full document extraction without test evidence.
14. Do not proceed to the next phase until its exit gate is satisfied or a documented exception is approved.

## Per-phase completion report template

Phase: [number/name]
Implemented: [concrete components/files]
Preserved behavior: [what remains working]
Tests: [command + pass/fail + coverage notes]
Evaluation: [dataset version + metrics + comparison]
Security: [tenant/ACL/injection/deletion results]
Known gaps: [specific and reproducible]
Operational notes: [config, migration, resource use, rollback]
Decision: PASS / BLOCKED / APPROVED EXCEPTION
Next allowed phase: [phase]

# 21. Main risks and mitigations

| **Risk** | **Mitigation** |
| --- | --- |
| Dari quality lags Iranian Persian scores | Create a first-class Dari glossary and a native-speaker held-out dataset; publish separate language metrics and do not hide failures in an aggregate. |
| OCR / RTL table extraction corrupts key values | Route scanned pages explicitly, retain page images, add extraction confidence and review-required status, use table-specific fixtures. |
| Embedding leaderboard overstates retrieval capability | Inspect per-task retrieval and reranking metrics; run domain and Dari retrieval experiments on fixed queries. |
| Chunking loses exceptions or procedure dependencies | Structure-aware parent-child chunks, table/step preservation and multi-hop test cases. |
| Document updates leave stale answers | Immutable revisions, atomic activation, cascaded index/cache invalidation and scheduled reconciliation. |
| Tenant leakage | Identity-derived tenant scope, RLS, prefiltering, per-chunk ACL and adversarial cross-tenant tests. |
| Indirect prompt injection | Treat sources as untrusted, scan/quarantine, delimit evidence, restrict actions and red-team at CI time. |
| Model or dependency license blocks sale | Maintain an SBOM/model registry and legal review before distribution or hosted commercial use. |
| Unexpected LLM cost/latency | Measure token mix, queueing and GPU throughput; use model routing, caching with permission scope, context limits and quotas. |
| Product scope expands into transaction bot | Separate RAG FAQ from live APIs and action workflows; enforce separate permission and audit paths. |

# 22. Final implementation order and definition of done

The correct order is: inspect and preserve the existing system; define the target customer and benchmark; establish tenancy/security and durable data foundations; implement Persian/Dari text processing; implement reliable parsing/OCR and document lifecycle; benchmark chunking and embedding; build hybrid retrieval and reranking; add grounded generation and verifiable citations; build admin/chat/API interfaces; integrate live business APIs only where required; then prove security, quality, concurrency, operations and licensing through a pilot.

| **Final definition of done** A tenant administrator can securely add, revise, approve and delete knowledge; the system indexes it reproducibly; an authorized user can ask Persian or Dari questions; retrieval is measured; each sourced claim cites a real page/section/revision; unsupported questions abstain; tenant boundaries and deletion are tested; the service survives its agreed load profile; and the deployment, backup, rollback, license and operating procedures are documented. |
| --- |

# References and technical verification

External references checked for this roadmap on 07 December 2026. Model leaderboard snapshots are time-sensitive; re-check the model revision, per-task metrics and license immediately before implementation and again before commercial release.

[R1] PTEB Persian Text Embedding Benchmark leaderboard (snapshot reports 28 Jul 2026; 34 models; aggregate score combines multiple task families). [Open source](https://theaggregate.ai/benchmark?slug=pteb)

[R2] PTEB leaderboard raw task data (per-task metrics including MIRACL retrieval/reranking). [Open source](https://huggingface.co/spaces/opll-org/pteb-leaderboard/blob/main/leaderboard_data.jsonl)

[R3] F2LLM-v2 model card / family (model sizes, multilingual coverage, Apache-2.0 license). [Open source](https://huggingface.co/codefuse-ai/F2LLM-v2-4B)

[R4] Qwen3-Embedding-4B model card; Qwen3-Reranker-0.6B model card. [Open source](https://huggingface.co/Qwen/Qwen3-Embedding-4B)

[R5] BGE-M3 documentation: multilingual, dense, sparse and multi-vector retrieval functions. [Open source](https://bge-model.com/bge/bge_m3)

[R6] Qdrant hybrid and multi-stage queries: dense/sparse search and RRF/DBSF fusion. [Open source](https://qdrant.tech/documentation/search/hybrid-queries/)

[R7] Qdrant multitenancy guidance: payload partitioning, dedicated shards and tiered tenancy. [Open source](https://qdrant.tech/documentation/manage-data/multitenancy/)

[R8] pgvector project documentation: vector indexes, HNSW/IVFFlat, sparse vectors and full-text hybrid search. [Open source](https://github.com/pgvector/pgvector)

[R9] PostgreSQL text search types and lexeme model. [Open source](https://www.postgresql.org/docs/current/datatype-textsearch.html)

[R10] Hazm Persian NLP toolkit documentation / maintained project. [Open source](https://github.com/roshan-research/hazm)

[R11] PaddleOCR PP-OCRv5 multilingual recognition language list (Arabic model includes Persian). [Open source](https://www.paddleocr.ai/main/en/version3.x/algorithm/PP-OCRv5/PP-OCRv5_multi_languages.html)

[R12] Docling OCR documentation and supported OCR engines / language configuration. [Open source](https://github.com/docling-project/docling/blob/main/docs/concepts/OCR.md)

[R13] Ragas available metrics for RAG evaluation. [Open source](https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/)

[R14] PyMuPDF text extraction recipes and layout/reading-order caveats. [Open source](https://pymupdf.readthedocs.io/en/latest/recipes-text.html)

[R15] OWASP RAG Security Cheat Sheet. [Open source](https://cheatsheetseries.owasp.org/cheatsheets/RAG_Security_Cheat_Sheet.html)

[R16] OWASP LLM01:2026 Prompt Injection. [Open source](https://genai.owasp.org/llm2026/llm012026-prompt-injection/)

[R17] Qwen3 repository: open-weight model family and Apache-2.0 license statement. [Open source](https://github.com/QwenLM/Qwen3)

[R18] Jina embeddings v5 text-small model card (license CC-BY-NC-4.0). [Open source](https://huggingface.co/jinaai/jina-embeddings-v5-text-small)

[R19] EmbeddingGemma model card (Gemma terms, 300M model, multilingual coverage). [Open source](https://huggingface.co/h2oai/embeddinggemma-300m)

[R20] Open Persian LLM leaderboard snapshot; multiple-choice Persian tasks, not RAG evaluation. [Open source](https://theaggregate.ai/benchmark?slug=open-persian-llm-leaderboard)

## Source documents reviewed

An Advanced RAG Chatbot for Persian.docx (5-page architecture and requirements note) and Pasted text (20261206-211743).txt (Master Engineering Prompt, 790 lines).

Implementation Roadmap  |  07 December 2026  |  Page
