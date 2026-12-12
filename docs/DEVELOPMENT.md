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
