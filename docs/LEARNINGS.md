# LEARNINGS.md — verified gotchas (append; each with date and how it was verified)

## L-001 · 2026-12-09 · Persian PDF text layer from common generators is often wrong
- **Observed:** PDFs generated from DOCX with LibreOffice (font DejaVu Sans) and from HTML with WeasyPrint 70.0 render correctly but their text layer, extracted with `pdftotext` and PyMuPDF 1.2x, has: lam-alef ligature swapped («کالا» -> «کاال», «محصولات» -> «محصوالت»), displaced ezafe hamza («شمارهٔ» -> «شمار ٔه») in LibreOffice output, digits/Latin tokens glued to neighbouring words («از۱»), table cells read in a mixed order.
- **Verified how:** extraction of `evals/corpus_synthetic/shop/PDF/*.pdf` in the agent sandbox; same lam-alef swap with 4 different installed fonts.
- **Not yet known:** whether Word-exported PDFs behave the same; whether other parsers (Docling, pdfminer-based) or OCR do better.
- **Consequence for the plan:** step 3.6 must test several extractors on these fixtures and on real owner PDFs; step 3.9 quality gate needs a Persian-specific garbling check (e.g. lexicon/n-gram check for «اال»-style swaps); OCR fallback (3.7) may be the reliable route for some PDFs. Do not assume "digital PDF = clean text".

## L-002 · 2026-12-09 · Agent sandbox network allow-list
- Package installs from PyPI/npm work; Hugging Face is not on the allow-list at the time of writing. Model downloads and GPU benchmarks therefore run as `RUN-LOCALLY` (see `docs/WORKFLOW.md` §4). Re-check in step 0A.4.

## L-003 · 2026-12-12 · Ruff 0.17 formats Markdown by default
- **Observed:** `ruff format .` (ruff 0.17.7) reported 65 files, including every `README.md`; Markdown would be rewritten by the formatter.
- **Verified how:** `ruff format --check --verbose .` listed `*.md` files as included.
- **Consequence:** `pyproject.toml` excludes `*.md` (and `docs/reference`, `evals`) from ruff so documentation is never reformatted by tooling.

## L-004 · 2026-12-12 · `make` is not available on the owner's Windows machine
- Use `python scripts/tasks.py <task>`; the Makefile is only a thin wrapper for Linux/CI.

## L-005 · 2026-12-12 · The reference plan's MinIO and Redis choices are outdated
- MinIO Community Edition: maintenance mode (Dec 2025), no official images/binaries since Oct 2025, repo archived Apr 2026. Redis ≥ 8 is tri-licensed with AGPLv3; ≤ 7.2 is BSD. Both were "locked" baseline items in the reference documents (dated 2026-12-07), so licence/maintenance status of every infrastructure component must be checked when it is first used (decisions D-028, D-029).
- pgvector 1.0.0 appeared on 2026-12-08, one day after the reference documents; stay on 0.8.7 until we test the new defaults.

## L-006 · 2026-12-12 · The sandbox can run PostgreSQL after all
- `apt-get install postgresql postgresql-16-pgvector` works as root (Ubuntu mirror is on the allow-list), so integration tests, migrations and (later) RLS tests run for real in the agent's sandbox on **PostgreSQL 16** (production images use 18). Processes do not survive between tool calls: start the cluster in the same command (`pg_ctlcluster 16 main start`). Docker is still unavailable there. Differences 16 vs 18 are re-checked by the owner's run on the Docker stack.
- Savepoint ordering in tests: use `with pytest.raises(X), session.begin_nested():` (nested savepoint inside `raises`), otherwise the savepoint release fails on an aborted transaction.

## L-007 · 2026-12-12 · "Healthy container" does not prove the app can log in
- Owner's run of step 1.3: containers healthy, `stack-check` (step 1.2) had passed, but `migrate` failed with *password authentication failed* from Windows, and 27 integration tests were silently skipped. The 1.2 checks only ran commands **inside** the container (local trust authentication), so they could not catch a host-side problem: another program listening on port 5432, or a data volume created with another password.
- Fixes: `stack-check` now also logs in from the host through the published port; new `db-check` diagnoses the cause; `migrate` shows a short explanation instead of a traceback; integration tests now **fail** (not skip) when the server rejects the password; default host ports moved to 55432/56379 (D-032).
- General rule: a check must exercise the same path the application uses.

## L-007 update · 2026-12-13 · Cause confirmed on the owner's machine
`db-check` showed another program (PID 7060) listening on `0.0.0.0:5432`; the container password was correct. After `reset` + new `.env` (ports 55432/56379) all six `stack-check` items passed and `migrate` + 85 tests succeeded on PostgreSQL 18.7.

## L-008 · 2026-12-13 · `localhost` made the test suite take 13-16 minutes on Windows
- The owner's full `check` took 792 s (and 1006 s once, with a timeout while a VPN was switched on) versus 6 s in the sandbox. Error text showed psycopg first trying `::1` (IPv6) on the published port, which Docker does not open (`127.0.0.1` only), and waiting for a timeout on every new connection.
- Fix (D-033): generated URLs use `127.0.0.1`; `env-fix` patches an existing `.env`; engines use `connect_timeout=10`. Expected run time after the fix: seconds.
- VPN note: switching a VPN on/off can briefly break Docker's localhost port forwarding on Windows; re-run the command.

## L-009 · 2026-12-14 · `SET LOCAL ROLE` alone is not a tenant boundary
`SET ROLE` permissions come from the **session user**, not the current role. If the application logs in as a superuser or table owner, any SQL running in a tenant transaction can `RESET ROLE` and see everything. The boundary needs a restricted login (NOINHERIT, no powerful memberships); a test proves `RESET ROLE` then leaves no table privileges (D-037).

## L-010 · 2026-12-14 · `INSERT ... RETURNING` needs SELECT
ORM inserts of rows with server-generated keys add `RETURNING`, which requires SELECT privilege. `rag_auth` may only append audit events, so the audit writer (step 1.9) must use a plain INSERT without `RETURNING`.

## L-011 · 2026-12-14 · Starlette now wants `httpx2`
Starlette ≥ 1.0 imports `httpx2` first and warns when only `httpx` is installed; the test suite runs with `-W error::DeprecationWarning`-clean output after switching (D-036).

## L-012 · 2026-12-21 · A failed install produced a misleading type-check report
Owner's `pip install -e ".[dev]"` stopped on `opentelemetry-api>=1.44.0 (from fastapi): from versions: none` (FastAPI has required it since well before 0.150; PyPI serves it for Python 3.12, checked 2026-12-21; a fresh Linux venv installs everything from the lock file). The follow-up `check` ran `mypy` with half the packages missing and printed nine confusing errors. Probable causes on the owner's side: network/VPN or a stale pip cache with pip 24.2. Fixes: `tasks.py setup` (upgrade pip, retry without cache), a preflight that names missing packages, and CI installing from the lock file (D-040).

## L-013 · 2026-12-21 · Celery has no type information; tests can run a real worker
`mypy` needs `ignore_missing_imports` for `celery`/`kombu`. `celery.contrib.testing.worker.start_worker(app, pool="solo", perform_ping_check=False)` runs a real worker thread inside pytest, so the broker round trip is tested without a separate process.

## L-014 · 2026-12-21 · `SET LOCAL ROLE` + `RETURNING` + audit: three details that bit once
Covered by L-009/L-010; the audit writer and worker job helpers are the reference implementations (plain INSERT for the append-only table, `RETURNING` only on tables the role may read).

## L-015 · 2026-12-23 · A scripted edit that silently matched nothing shipped a broken feature
`str.replace()` without an assertion did nothing when `ruff format` had re-wrapped the target list, so the tasks `setup`, `db-backup`, `db-restore` existed as functions but were missing from the name list ("Unknown task"). The unit tests exercised helper functions, not the command wiring. **Rules:** every scripted edit must assert that its target text was found (`assert old in text`); keep one registry instead of parallel lists; test the wiring of every command through its public entry point (D-041).

## L-016 · 2026-12-23 · Moving or renaming the project folder breaks `.venv`
A virtual environment stores absolute paths. After the owner moved the project (new path also contains spaces), the editable install pointed to the old folder: `ModuleNotFoundError: No module named 'rag'`. Fix: delete `.venv`, create it again and run `tasks.py setup`; the preflight now says so. Paths with spaces work (tested). The earlier "pip could not find opentelemetry-api" failure was transient (the same package downloaded normally later; `pip config list` was empty).

## L-017 · 2026-12-30 · An unanchored ignore rule dropped a source package
`.gitignore` had `models/` (meant for model weights). It also matched `packages/rag/db/models/`, which was never committed: everything passed locally, CI failed on a fresh clone (`No module named 'rag.db.models'`). Ruff skips ignored files too, so they were also never linted. Fix: `/models/` (anchored) and `tests/unit/test_gitignore.py`. Verify deliveries on a **fresh clone**, not on the working tree.

## L-018 · 2026-12-30 · Text-mode stdin adds `\r` on Windows
`subprocess.run(..., text=True, input=...)` turned `\n` into `\r\n`; `git check-ignore --stdin` kept the `\r`, so file-name patterns could be missed (a false pass). Use `-z` with bytes. The same run showed `models/` ignored again on the owner's machine (ruff checked 69 files instead of 75).
