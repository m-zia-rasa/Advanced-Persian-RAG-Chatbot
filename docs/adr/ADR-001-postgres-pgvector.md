# ADR-001: PostgreSQL + pgvector as the V1 system of record and vector index
Status: accepted (baseline confirmed; benchmark may add exceptions)
Date: 2026-12-10
Context: One database must hold tenants, documents, revisions, chunks, vectors, audit data and enforce row-level isolation. Pilot scale is small (A-08, A-12). References recommend starting with Postgres + pgvector and adding a dedicated vector DB only on measured need [V0 §3.3] [RM §5].
Options considered:
- A. PostgreSQL + pgvector (HNSW/IVFFlat) — one system, RLS, transactions, simple backup; recall/latency limits at large scale.
- B. PostgreSQL + Qdrant (or similar) — better ANN features at scale; second system to secure, sync, delete from, and back up.
- C. OpenSearch for lexical + vector — strong hybrid search; heavy to operate for a solo developer.
Decision: A for V1, pinned to **PostgreSQL 18 + pgvector 0.8.7** (D-030); pgvector 1.0.0 (2026-12-08) is evaluated after Phase 4. Keep a `VectorStore` interface so B/C remain possible.
Evidence: reference documents; pgvector current version and hosting support **not yet verified** (research items for steps 1.2, 4.6 and ADR-007). Dimension/size estimate: 1024-dim float32 ≈ 4 KB per vector.
Consequences: Deletion, ACL filtering and RLS stay transactional with the rest of the data. Vector index tuning (HNSW parameters) becomes our job (step 4.6, 9.5).
Revisit trigger: measured recall/latency miss at the target corpus size, or filtered-search performance problems that tuning cannot fix.
