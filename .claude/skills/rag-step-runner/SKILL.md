---
name: rag-step-runner
description: Execute one step of the Persian/Dari RAG IMPLEMENTATION_PLAN end to end (read state, do the step, verify, report, update PROGRESS). Use whenever the owner says "continue", "next step", or names a step number.
---

# rag-step-runner

1. Read `AGENTS.md`, `PROGRESS.md` (current step, blockers), the step card in `IMPLEMENTATION_PLAN.md`, then only the spec sections the card cites.
2. Check the step tags:
   - `RESEARCH` -> follow skill `model-research` before deciding anything.
   - `NEEDS-HUMAN-DATA` -> if the data is missing, ask the owner (one question, with a proposed default); do not invent data.
   - `RUN-LOCALLY` -> write the script + Dari instructions in `docs/HUMAN_TASKS.md`; never invent results.
   - `[H]` -> write numbered Dari steps for the owner; do not do it yourself.
3. Tell the owner in Dari (3-5 lines): step, planned output, what you need from them.
4. Work on branch `phase-<N>/step-<N.M>-<slug>`. Inspect existing code before changing it.
5. Write tests with the feature; run them; capture exact commands and results.
6. For anything touching tenants, documents, retrieval, answers, or uploads, also apply skill `tenant-security-review`.
7. Verify against the card's **Verify** line. If it fails, report BLOCKED/PARTIAL honestly.
8. Write the step report (`docs/templates/step-report.md`), update `PROGRESS.md` (checklist, current step, session log), log decisions in `DECISIONS.md`.
9. If the step is a phase gate, use `docs/templates/phase-report.md` and do not mark PASS unless the gate is met.
10. Close with: what is done, what is verified vs unverified, what the owner must do next.
