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
