# ADR-005: Shared database, shared schema, `tenant_id` on every row, enforced by Postgres RLS
Status: accepted (baseline confirmed)
Date: 2026-12-10
Context: Many customers on one platform with strict isolation, low cost, and one codebase [V0 §4] [RM §13.2]. Threats T-01..T-06 in `docs/security/threat-model.md`.
Options considered: A. Shared schema + `tenant_id` + RLS. B. Schema per tenant. C. Database per tenant.
Decision: A, with: non-superuser non-owner runtime role; `ENABLE` + `FORCE` RLS with `USING` and `WITH CHECK`; tenant context set per transaction and reset on pooled connections; filters before ranking in addition to RLS; per-tenant object-storage prefixes and cache keys. C stays available for a customer who contractually requires physical separation.
Evidence: reference documents; the specific behaviour of transaction-local settings under a connection pooler is a **research item** (ADR-007 if a managed pooler is used).
Consequences: Every new table needs a policy and a negative test (tenant-security-review skill). Migrations must not run as the runtime role.
Revisit trigger: a customer needs physical isolation; or RLS overhead/complexity breaks performance targets.
