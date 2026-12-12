# ADR-003: Redis + Celery workers for ingestion and indexing
Status: accepted (baseline; a lighter queue is allowed if justified in step 1.8)
Date: 2026-12-10
Context: Parsing, OCR and embedding are slow and must be durable, retryable and idempotent, and must not starve chat requests [V0 §9.5] [RM §7.2, §18.2].
Options considered: A. Celery + Redis. B. A Postgres-backed job queue (fewer moving parts). C. Cloud-managed queue.
Decision: A as baseline, **using Valkey (BSD-3, Redis protocol) as the broker instead of Redis** (D-029: Redis 8+ is AGPLv3/SSPLv1/RSALv2). During step 1.8 compare with B because a solo developer on a free/low-cost host benefits from fewer services; choose B only if it keeps idempotency, retries, dead-letter visibility and tenant-context propagation.
Evidence: reference documents; no benchmark yet.
Consequences: One more service (Redis) in Compose; tenant context must be passed in every job (N3).
Revisit trigger: operational burden or hosting limits make Redis impractical (see ADR-007), or job volume needs scheduling features the chosen queue lacks.
