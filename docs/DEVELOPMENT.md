# Development guide

## Requirements
Python **3.12+** (verified with 3.12.3), Git. Docker Desktop arrives with step 1.2. No `make` needed on Windows.

## First-time setup
Windows (PowerShell), inside the project folder — no activation needed:
```
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe scripts\tasks.py check
```
Linux/macOS:
```
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
python scripts/tasks.py check        # or: make check
```
Expected end of output: `OK: check` and `10 passed`.

## Tasks (`python scripts/tasks.py <task>`)
| Task | Runs |
|---|---|
| `lint` | `ruff check .` + `ruff format --check .` (Python only; Markdown is excluded) |
| `format` | `ruff check --fix .` + `ruff format .` |
| `typecheck` | `mypy` (strict, pydantic plugin) |
| `test` | `pytest` |
| `check` | lint + typecheck + test (what CI will run) |

## Conventions
- Source in `packages/` (`rag.*`, `persian_dari`); tests in `tests/{unit,integration,security}`; import roots are `rag` and `persian_dari`.
- Settings only through `rag.core.config.Settings`; secrets are `SecretStr`; `.env` is local and ignored; `.env.example` lists names only.
- Pin exact versions (`==`) in `pyproject.toml`; refresh `constraints/lock-py312-linux.txt` when dependencies change; check licences before adding a dependency (N12).
- Optional: `pre-commit install` runs the hooks in `.pre-commit-config.yaml` before each commit (validated 2026-12-12; hooks: whitespace/EOF/line endings, YAML/JSON, large files, private keys, ruff).

## Local stack (step 1.2) — needs Docker Desktop running
| Task | What it does |
|---|---|
| `env-init` | creates `.env` from `.env.example` with fresh random passwords (refuses to overwrite) |
| `up` | `docker compose up -d --wait`: PostgreSQL 18 + pgvector 0.8.7 and Valkey 9.2.2, waits until healthy |
| `stack-check` | verifies Docker, Postgres (version 18, pgvector installed, **login from this computer through the published port**) and Valkey (`PING`) and prints PASS/FAIL per check |
| `db-check` | explains in plain words why the application cannot log in to the dev database (other program on the port? old volume password? Docker not running?) |
| `ps`, `logs` | status / last 100 log lines |
| `down` | stops containers, keeps data |
| `reset` | deletes the local database/queue volumes after you type `RESET` |

Windows: `.\.venv\Scripts\python.exe scripts\tasks.py <task>`. Ports are published on 127.0.0.1 only. Init SQL (`infra/postgres/init/`) runs only when the database volume is first created. Compose reads secrets from `.env` (git-ignored); the file itself contains none.

## Database (step 1.3)
- Models live in `packages/rag/db/models/`; shared vocabularies in `packages/rag/core/enums.py` (CHECK constraints are generated from them).
- Migrations: `alembic.ini` + `migrations/`. Apply with `python scripts/tasks.py migrate` (needs the stack from `up`; it first tests the login and runs `db-check` instead of printing a long traceback). New migration: `python -m alembic revision --autogenerate -m "message"`, then **review it by hand** (the first one needed a manual FK ordering fix and triggers).
- `python scripts/tasks.py check` also runs the integration tests when `DATABASE_URL` in `.env` points to a running PostgreSQL (each test run creates and drops its own temporary databases); without a database they are skipped.
- `python scripts/tasks.py licences` lists dependency licences and fails on unreviewed copyleft (report: `docs/research/dependency-licences.md`).
