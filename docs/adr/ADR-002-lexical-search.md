# ADR-002: Lexical search with PostgreSQL full-text over a Persian-normalized token field
Status: accepted (baseline confirmed)
Date: 2026-12-10
Context: Exact words, product codes, numbers, dates and names must be found even when embeddings miss them. Persian needs custom handling: ZWNJ variants, Yeh/Kaf variants, digit forms, no English stemming/stop-words [V0 §6, §3.3] [RM §5.1, §6].
Options considered:
- A. Postgres FTS on a precomputed normalized token column using the `simple` configuration + separate exact-identifier fields.
- B. OpenSearch/Elasticsearch with a Persian analyzer.
- C. Trigram/BM25 extension inside Postgres.
Decision: A for V1, plus an exact-identifier channel (codes, USSD, SKUs, dates) that bypasses tokenization damage (see audit finding F-02).
Evidence: reference documents; old chatbot's destructive normalization broke codes (audit F-02). Postgres extension availability for BM25-style ranking not verified.
Consequences: Normalization quality (Phase 2) directly drives lexical recall; tests on the shop corpus codes (SKU-xxxx) are mandatory.
Revisit trigger: lexical recall on the labelled set below target after normalization tuning, or ranking quality needs BM25 features Postgres FTS lacks.
