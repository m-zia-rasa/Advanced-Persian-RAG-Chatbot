# WORKFLOW.md — How we work, step by step

## 1. The loop (every session)

```
Owner starts a session  ->  "Continue" (or names a step)
Agent: reads AGENTS.md -> PROGRESS.md -> current step card -> cited spec sections
Agent: says what it will do + what it needs from the owner (3–5 lines, Dari)
Agent: does the work on a step branch; runs what it can; writes scripts for what it can't
Owner: runs RUN-LOCALLY items, pastes results; does [H] tasks
Agent: verifies, writes the step report, updates PROGRESS.md (+ DECISIONS.md if needed)
Owner: reviews/merges the PR  ->  next step
```
Rule of thumb: if the step is bigger than one session, split it into sub-steps (`3.6a`, `3.6b`) in `PROGRESS.md`; never leave a step half-done without noting exactly where it stopped.

## 2. Step sizing and stop conditions

- Prefer small PRs: one step, one branch, one report.
- Stop and ask when: a gate fails; a licence is unclear; real data or a secret would be needed; a destructive action is required; the plan seems wrong (AGENTS.md §7).

## 3. Working through the GitHub connector

1. **Read:** list/read files from the repo (start with `AGENTS.md`, `PROGRESS.md`).
2. **Branch:** create `phase-<N>/step-<N.M>-<slug>`.
3. **Write:** commit changes to that branch (several files per commit are fine).
4. **PR:** open a pull request whose description is the step report (§6).
5. **Owner merges** after review. The agent then updates `PROGRESS.md` (in the next PR or the same branch before merge).
6. Never commit to `main` directly (except the owner's initial upload in 0A.1). Never rewrite history.

## 4. Execution environments (fill/confirm in step 0A.4)

| Capability | Agent sandbox (chat) — *to verify in 0A.4* | Owner's machine / Colab / server |
|---|---|---|
| Read/write repo via GitHub | Yes, if the connector is attached | Yes |
| Run Python unit tests, linters, parsers on small fixtures | Likely yes (pip install allowed from PyPI) | Yes |
| Run Postgres/Redis/MinIO | Possibly (apt/pip based); not Docker — verify | Yes, via Docker Compose |
| Download models from Hugging Face | **Not allowed by the sandbox network allow-list at the time of writing** — verify | Yes |
| GPU, embedding/LLM benchmarks, load tests | No | Yes (`RUN-LOCALLY`) |
| Vercel / Supabase / cloud consoles | No | Yes — agent writes the exact steps in `docs/HUMAN_TASKS.md` |
| Native Dari review | No | Human only |

`RUN-LOCALLY` protocol: the agent writes a script + a one-paragraph "how to run" (Dari) + the exact output format it needs; the owner runs it and pastes the output (or commits it under `evals/reports/raw/`); the agent analyses it. **The agent never invents benchmark numbers.**

## 5. Branch / commit / PR conventions

- Branch: `phase-3/step-3.5-docx-parser`
- Commit: `feat(ingestion): DOCX parser with table and footnote extraction [3.5]` (types: feat, fix, test, docs, chore, refactor, perf, sec)
- PR title: `[3.5] DOCX parser`; PR body = step report (§6).

## 6. Step report template (paste into the PR; keep it short)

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
