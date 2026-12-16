# ADR-005: Shared database, shared schema, `tenant_id` on every row, enforced by Postgres RLS
Status: accepted (baseline confirmed)
Date: 2026-12-10
Context: Many customers on one platform with strict isolation, low cost, and one codebase [V0 §4] [RM §13.2]. Threats T-01..T-06 in `docs/security/threat-model.md`.
Options considered: A. Shared schema + `tenant_id` + RLS. B. Schema per tenant. C. Database per tenant.
Decision: A, with: non-superuser non-owner runtime role; `ENABLE` + `FORCE` RLS with `USING` and `WITH CHECK`; tenant context set per transaction and reset on pooled connections; filters before ranking in addition to RLS; per-tenant object-storage prefixes and cache keys. C stays available for a customer who contractually requires physical separation.
Evidence: reference documents; the specific behaviour of transaction-local settings under a connection pooler is a **research item** (ADR-007 if a managed pooler is used).
Consequences: Every new table needs a policy and a negative test (tenant-security-review skill). Migrations must not run as the runtime role.
Revisit trigger: a customer needs physical isolation; or RLS overhead/complexity breaks performance targets.

## Implementation notes (steps 1.5-1.7, 2026-12-14)
- Roles `rag_app` and `rag_auth` (NOLOGIN) + a restricted NOINHERIT login for the running app (`rag.db.provision`); migrations/owner never serve tenant requests. Decision D-037.
- Policies are created by migration 0003; RLS is enabled and forced on all tenant tables, `audit_event`, `tenant`, `app_user`. A tenant sees only its own `tenant` row and only the users who are members of it.
- Verified by 70 database tests through the restricted login (cross-tenant read/insert/update/delete, missing context, pooled-connection reuse, `RESET ROLE`/`SET ROLE` escape attempts, privileges of both roles).
