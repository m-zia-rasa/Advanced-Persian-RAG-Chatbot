# WORKFLOW.md — How we work, step by step

## 1. The loop (every session)

```
Owner starts a session  ->  "Continue" (or names a step)
Agent: reads AGENTS.md -> PROGRESS.md -> current step card -> cited spec sections
Agent: says what it will do + what it needs from the owner (3–5 lines, Dari)
Agent: does the work in a sandbox clone; runs what it can; writes scripts for what it can't; commits to main
Owner: runs RUN-LOCALLY items, pastes results; does [H] tasks
Agent: verifies, writes the step report, updates PROGRESS.md (+ DECISIONS.md if needed)
Owner: reviews/merges the PR  ->  next step
```
Rule of thumb: if the step is bigger than one session, split it into sub-steps (`3.6a`, `3.6b`) in `PROGRESS.md`; never leave a step half-done without noting exactly where it stopped.

## 2. Step sizing and stop conditions

- Prefer small PRs: one step, one branch, one report.
- Stop and ask when: a gate fails; a licence is unclear; real data or a secret would be needed; a destructive action is required; the plan seems wrong (AGENTS.md §7).

## 3. Working through the GitHub connector (direct commits, D-023)

> **Status 2026-12-10: read-only.** A test write returned 403, so the fallback in item 7 is active. Re-test after the owner grants write permission (one small commit).

1. **Read:** clone the repo in the sandbox (`git clone https://github.com/m-zia-rasa/Advanced-Persian-RAG-Chatbot.git`) or read files with the connector. Start with `AGENTS.md`, `PROGRESS.md`.
2. **Work in the clone:** write code/docs, run tests/linters there.
3. **Publish:** push the changed text files to `main` with the GitHub tool in one commit per step; commit message format in `AGENTS.md` §6.
4. **Record:** update `PROGRESS.md` (same commit or an immediate follow-up) and, at a phase gate, give the owner the phase summary (commit list + what was built + evidence).
5. **Risky changes** (data-altering migrations, deletions, big upgrades) go on a branch with a pull request for the owner to merge.
6. Binary files are uploaded by the owner. Never force-push or rewrite history.
7. Fallback when direct writing is impossible: keep the full project in the sandbox and deliver a ZIP + commit messages at the end of each phase.

## 4. Execution environments (fill/confirm in step 0A.4)

| Capability | Agent sandbox (chat) — verified 2026-12-10 | Owner's machine / Colab / server |
|---|---|---|
| Read/write repo via GitHub | Read: yes (`git clone` of the public repo works). Write: **403 on 2026-12-10 (read-only connector)**; when allowed: text files only via the GitHub tool; no `git push` from the sandbox | Yes |
| Python 3.12, Node 22, git | Yes | Yes |
| `pip` / `npm` installs from PyPI / npm | Yes (e.g. `hazm` downloads fine) | Yes |
| Run unit tests, linters, parsers on small fixtures | Yes | Yes |
| Docker, Postgres, Redis | **Not installed** (installing via apt unverified) — DB/integration tests with a real Postgres are `RUN-LOCALLY` unless apt works | Yes, via Docker Desktop (Windows 11 needs WSL2 — verify in step 1.2) |
| Hugging Face model downloads | **Blocked** (no connection) | Yes |
| Calling LLM APIs (Gemini, Groq, …) | **Blocked** (no connection) — unit tests must use fakes; real-model checks are `RUN-LOCALLY` | Yes (with the owner's API keys in `.env`) |
| GPU, embedding/LLM benchmarks, load tests | No | Colab free GPU / owner's machine (`RUN-LOCALLY`) |
| Vercel / Supabase / cloud consoles | No (a Vercel connector exists but is not used without the owner's request) | Yes — steps written in `docs/HUMAN_TASKS.md` |
| Native Dari review | No | Owner reads informally (D-016) |

`RUN-LOCALLY` protocol: the agent writes a script + a one-paragraph "how to run" (Dari) + the exact output format it needs; the owner runs it and pastes the output (or commits it under `evals/reports/raw/`); the agent analyses it. **The agent never invents benchmark numbers.**

## 5. Commit conventions

- Direct commits to `main`, one per step: `feat(ingestion): DOCX parser with table and footnote extraction [3.5]`
- Types: feat, fix, test, docs, chore, refactor, perf, sec. Body: bullet list of files + Verify result.
- Branch (only for risky changes): `phase-3/step-3.5-docx-parser` + pull request whose description is the step report.

## 6. Step report template (use in the commit body / phase summary; keep it short)

```text
Step: [N.M] [title]
Status: PASS / BLOCKED / PARTIAL
Implemented: [files/modules and behaviour]
Preserved behaviour: [what existing functionality still works]
Tests: [exact commands] -> [pass/fail counts; notable omissions]
Evaluation: [dataset version, metrics, comparison to baseline — or "n/a"]
Security: [tenant/ACL/injection/deletion/cache/secret considerations]
Decisions: [D-xxx / ADR-xxx added or "none"]
Known gaps: [specific, reproducible]
Needs from owner: [RUN-LOCALLY / data / review / decision]
Next step: [N.M+1]
```

### Phase report / gate template (end of each phase; from V0 §22 and RM §20)

```text
Phase: [number and name]
Gate: [quote the gate from IMPLEMENTATION_PLAN.md]
Implemented: …
Preserved behaviour: …
Tests: [commands, results, coverage]
Evaluation: [dataset version + metrics + baseline comparison]
Security: [tenant, ACL, injection, deletion, cache, secrets]
Operations: [config, migrations, worker, monitoring, rollback]
Known gaps: …
Decision: PASS / BLOCKED / APPROVED EXCEPTION (risk owner, mitigation, expiry)
Next allowed phase: …
```
Do not mark PASS when the gate is not met.

## 7. Handing over between sessions

At the end of every session the agent must leave `PROGRESS.md` accurate: current step, what was just finished, what is blocked and why, and the exact next action. A new session must be able to continue from `PROGRESS.md` alone.

## 8. Keeping the plan honest

- Found something wrong or missing in the plan? Do not silently work around it: log it in `DECISIONS.md` and tell the owner.
- Plan changes follow `IMPLEMENTATION_PLAN.md` §0.4 (research first, evidence, log, then change).
