# Architecture (step 0.7)

Version 1 · 2026-12-10 · Baseline from `[V0 §3, §4]` and `[RM §4, §5]`; open choices are ADRs in `docs/adr/`. Anything marked *(ADR-nnn)* is not final.

## 1. Style

A **modular monolith + background workers**: one Python codebase with strict internal package boundaries, deployed as a few processes (API, worker, web). No microservices, no agent framework. Every external dependency (parser, OCR, embedding model, vector store, reranker, LLM, auth) sits behind a typed interface so it can be swapped after benchmarking.

## 2. Logical architecture

```mermaid
flowchart TB
  subgraph Clients
    CHAT[Chat UI / widget]
    ADMIN[Admin portal]
    EXT[Customer systems via public API]
  end
  subgraph API[API process - FastAPI]
    AUTH[Auth + tenant resolution]
    ROUTES[Chat / documents / admin / API-key routes]
    RAG[RAG service: query understanding -> retrieval -> evidence gate -> generation -> citation validation]
  end
  subgraph WORK[Worker processes]
    ING[Ingestion: validate -> parse -> OCR? -> quality gate]
    IDX[Index builder: normalize -> chunk -> embed -> lexical + vector]
    REC[Reconciler / scheduled sync]
  end
  subgraph DATA[Data layer]
    PG[(PostgreSQL: system of record + pgvector + full-text + RLS)]
    OBJ[(Object store: originals, page images, tenant prefixes - filesystem or S3-compatible)]
    Q[(Queue / cache: Valkey)]
  end
  subgraph MODELS[Model providers - behind interfaces]
    EMB[Embedding]
    RER[Reranker]
    LLM[LLM]
    OCR[OCR]
  end
  CHAT --> ROUTES
  ADMIN --> ROUTES
  EXT --> ROUTES
  ROUTES --> AUTH
  ROUTES --> RAG
  ROUTES -->|upload| OBJ
  ROUTES -->|enqueue| Q
  Q --> ING --> OBJ
  ING --> PG
  ING --> IDX --> PG
  IDX --> EMB
  OCR -.-> ING
  RAG --> PG
  RAG --> RER
  RAG --> LLM
  REC --> PG
  REC --> OBJ
```

## 3. Main flows

**Ingestion (async, idempotent):** upload → validate/quarantine → store original (immutable) → parse (+ OCR if scanned) → quality gate (`review_required` / `failed` / `parsed`) → admin approval if needed → normalize → structure-aware chunk → embed → write dense + lexical + exact-ID indexes into a **staged index generation** → consistency check → atomic activation. States: plan §4.1.

**Question answering (sync, streamed):** authenticate → tenant from identity → normalize + classify query → (decompose if independent parts) → retrieve with tenant/ACL/active-revision/date filters **before ranking** (dense + lexical + exact ID) → fuse (RRF) → expand parents → rerank (if kept) → evidence gate → generate from delimited evidence with app-issued source IDs → validate citations/quotes/coverage → respond with `status` (plan §4.2).

**Lifecycle:** edit = new immutable revision; activation atomic; delete/revoke cascades to vectors, lexical rows, caches; reconciler repairs drift.

## 4. Package boundaries (target; fixed in step 1.1)

`core` (types, config, errors) · `tenancy` (identity, roles, ACL, RLS helpers) · `persian_dari` (normalization, tokens, locale profiles) · `ingestion` (validators, parsers, OCR, quality) · `chunking` · `indexing` (embeddings, lexical, vector, generations) · `retrieval` (query understanding, fusion, reranking, evidence gate) · `generation` (prompts, providers, citations, validators) · `conversations` · `integrations` · `evaluation` · `observability`. Rule: packages depend only "downwards" (e.g. `generation` may use `retrieval` types, never the reverse); provider SDKs are imported only inside adapter modules.

## 5. Deployment views

```mermaid
flowchart LR
  subgraph DEV[Developer machine - Windows 11 laptop]
    DC[Docker Compose: api, worker, postgres+pgvector, valkey]
  end
  subgraph PILOT[Pilot - option A: one cloud VM, same Compose images]
    VM[api, worker, postgres+pgvector, valkey, object files on disk]
  end
  subgraph PILOT2[Pilot - option B: managed Postgres + separate compute]
    DB[(Managed Postgres e.g. Supabase Pro)]
    CMP[Compute host: api + worker]
    WEB[Static/web hosting for UI e.g. Vercel]
  end
  subgraph CUST[Customer own server - later]
    CS[Same Compose/images]
  end
  DC -. same images .-> VM
  DC -. same images .-> CS
```
Same container images everywhere (NFR-11). Model providers are external APIs or local services chosen per environment (ADR-008). Hosting choice: ADR-007.

## 6. Cross-cutting invariants

| Concern | Invariant |
|---|---|
| Tenancy | Tenant from verified server identity; RLS enabled + forced; runtime DB role is non-owner/non-superuser; filters before ranking |
| Text | Original text immutable; normalized copy + offsets; normalizer versioned |
| Indexes | One embedding model + revision per active index generation; switch is atomic; rollback is one command |
| Answers | Evidence-only; app-generated, validated citations; explicit statuses |
| Security | Retrieved/uploaded text is untrusted data; no action tools in V1; secrets only in env/secret store |
| Observability | Trace per request with versions and scores; no raw private text by default |
| Config | Models, prompts, thresholds, chunking parameters are versioned configuration, not code constants |

## 7. Out of scope of this document

Detailed schemas (steps 1.3, 4.1), API contracts (8.6), UI design (8.x), connector contracts (8.8).

## 8. Implemented building blocks (Phase 1)
| Concern | Where | Notes |
|---|---|---|
| Settings | `rag.core.config` | validated; protected environments need complete, safe configuration |
| Database | `rag.db` (models, migrations 0001-0003, `rls`, `provision`) | composite tenant keys, forced RLS, restricted runtime login |
| Identity & tenancy | `rag.tenancy`, `rag.api.deps` | tenant resolved server-side; roles; document ACL filter |
| API | `rag.api.app.create_app` | `/health`, `/ready`, request ids, docs only in development |
| Audit | `rag.audit`, events `auth.failed`, `access.denied` | append-only table, redacted details, plain INSERT |
| Object files | `rag.storage` | filesystem backend, contract-tested (S3 later, D-038) |
| Workers | `rag.worker` | Celery; tenant-confined tasks; idempotent job helpers |
| Quality | `scripts/tasks.py`, `.github/workflows/ci.yml` | lint, strict types, tests on real PostgreSQL + broker, licences, secret scan |
