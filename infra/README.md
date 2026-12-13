# infra/

- `docker-compose.yml` — development stack: PostgreSQL 18 + pgvector 0.8.7, Valkey 9.2.2 (Redis protocol). Pinned images, healthchecks, ports on 127.0.0.1 only (host ports 55432 for PostgreSQL and 56379 for Valkey, chosen to avoid clashes with software already installed on the computer).
- `postgres/init/*.sql` — executed once when the database volume is first created. To re-run them, reset the volume: `python scripts/tasks.py reset` (**deletes dev data**).
- Use the task runner, not raw `docker compose`: `env-init`, `up`, `stack-check`, `ps`, `logs`, `down`, `reset` (see `docs/DEVELOPMENT.md`).
- Production/pilot images and manifests arrive in step 1.9 / Phase 9.
