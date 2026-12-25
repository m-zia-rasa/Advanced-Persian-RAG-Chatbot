# Backup and restore baseline (Gate 1)

What must be backed up for a working system: **(1)** the PostgreSQL database, **(2)** the object files (originals), **(3)** `.env`/secret store (kept separately and securely, never in git). Indexes and caches can be rebuilt from (1)+(2) (re-index command arrives in Phase 4).

## Development (Docker stack)
```
python scripts/tasks.py db-backup                      # -> backups/rag-YYYYMMDD-HHMMSS.dump (git-ignored)
python scripts/tasks.py db-restore backups/<file>.dump # asks you to type RESTORE
```
Copy the object folder (`OBJECT_STORE_PATH`, default `data/objects`) with the same timestamp (zip it or copy it to the same place as the dump).

## What was verified
- The dump/restore procedure (`pg_dump -Fc` + `pg_restore --clean --if-exists --no-owner`) was exercised on PostgreSQL 16 in the agent sandbox: row counts, forced row-level security, policies and the append-only triggers survive a restore (2026-12-14).
- The Docker commands (`db-backup`, `db-restore`) build the same pg_dump/pg_restore calls; their command construction is unit-tested. **A restore drill on the owner's Docker stack and a full "new server" drill are scheduled for step 9.6.**

## Restoring onto a new server
1. Create an empty database and run `python scripts/tasks.py migrate` first: migration 0003 creates the cluster-wide roles `rag_app` / `rag_auth` that the dump's grants refer to (dumps do not contain roles).
2. Re-create the restricted runtime login (`rag.db.provision.provision_runtime_role`) and set `RUNTIME_DATABASE_URL`.
3. Restore the dump, then restore the object files folder.
4. Run `python scripts/tasks.py check` (or the readiness endpoint `/ready`) before serving traffic.

## Production notes (to be finalised in Phase 9)
Scheduled encrypted backups kept off the server, tested restores, retention rules, tenant-aware restore for single-tenant requests, backup access limited to administrators (threat T-24).
