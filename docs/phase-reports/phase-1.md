# Phase report: 1 — Platform foundation, identity and tenancy

- **Date:** 2026-12-21 · **Decision:** **PASS** (2026-12-30, see the last section)
- **Gate:** tenant A cannot read/mutate tenant B via API, runtime DB role, or worker path; CI green; backup baseline documented.
- **Steps completed:** 1.1–1.9 (1.1–1.3 verified on the owner's machine; 1.4–1.9 verified in the sandbox)

| Gate condition | Evidence | Met? |
|---|---|---|
| Tenant A cannot read B through the **API** | `tests/integration/test_api_isolation.py` (24): forged `X-Tenant`, query/body tenant values, careless handler, alternating tenants on pooled connections | Yes (sandbox) |
| … through the **runtime DB role** | `tests/integration/test_rls.py` (≈50): cross-tenant select/insert/update/delete, missing context, reused connection, `RESET ROLE`/`SET ROLE` escape attempts, privileges of `rag_app`/`rag_auth`, audit trail | Yes (sandbox, PostgreSQL 16) |
| … through the **worker path** | `tests/integration/test_worker.py` (8): tenant-confined tasks, cross-tenant job claims invisible, 8-thread race tests, real broker round trip | Yes (sandbox, Redis 7.0) |
| CI green | `.github/workflows/ci.yml` exists, pinned and unit-tested; the same `tasks.py check` passes in a fresh venv installed from the lock file (365 passed) | **Open — first run on GitHub** |
| Backup baseline documented | `docs/deployment/backup.md`; real `pg_dump`/`pg_restore` round trip kept rows, forced RLS, 15 policies and both append-only triggers (PostgreSQL 16) | Yes (Docker restore drill: step 9.6) |

- **Tests:** 365 (unit 188 + database/API/worker integration), ruff, strict mypy, licence check, secret scan — all green in the sandbox. On the owner's machine 1.1–1.3 are confirmed (85 tests on PostgreSQL 18.7).
- **Security:** forced row-level security; restricted runtime login required in staging/prod (D-037); tokens verified with explicit algorithm allow-lists; failures audited without secrets.
- **Known gaps / open items:**
  1. **Owner's run** of the full suite on PostgreSQL 18 + Valkey (`docs/HUMAN_TASKS.md` §17) — includes Valkey compatibility of the Celery round trip (D-029).
  2. **First CI run on GitHub** after the push.
  3. Real identity provider not chosen or tested (`HttpJwks` only against a fake transport); S3 object backend not built (D-038); restricted runtime login not yet wired into a dev convenience task; Docker restore drill pending (9.6).
- **Next allowed phase:** Phase 2 (Persian/Dari language engine and evaluation harness) after the gate is confirmed.

## Update 2026-12-23 — bugs found by the owner's first run and fixed
1. `tasks.py setup` / `db-backup` / `db-restore` were not registered (silent scripted-edit failure, L-015) → one command registry + 41 wiring tests (D-041).
2. Moved project folder broke `.venv` (L-016) → preflight checks that the project is importable and explains the fix; `HUMAN_TASKS` §18.
3. Test totals after the fixes: **406 passed** (268 unit + 138 integration) on PostgreSQL 16 + Redis 7.0 in the sandbox. Still open: the owner's run on PostgreSQL 18 + Valkey and the first CI run on GitHub.

## Gate 1 closed — 2026-12-30: PASS
- Owner's run on Windows with the dev stack (PostgreSQL 18, Valkey): 405 passed, 1 skipped.
- First GitHub CI runs failed: `packages/rag/db/models/` had been ignored by git (L-017). Fixed in commit `060346e`.
- CI on `060346e` (PostgreSQL + Valkey services): **406 passed**, 0 skipped; ruff and mypy clean (log pasted by the owner).
- Remaining known gaps above (real identity provider, S3 backend, runtime-login convenience task, Docker restore drill) move forward unchanged.
