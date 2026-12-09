# AGENTS.md — Operating rules for any AI agent working in this repository

Project: **Persian / Afghan Dari RAG Platform** (owner: RASA). Read this file first in every session.

## 1. Session start protocol (always, in this order)

1. Read `AGENTS.md` (this file).
2. Read `PROGRESS.md` → find **Current step** and open **Blockers/Questions**.
3. Read the step card for that step in `IMPLEMENTATION_PLAN.md` (only that step + its phase header).
4. Read only the spec sections the card cites (`[V0 §n]`, `[RM §n]` in `docs/reference/`). Do not load whole reference files without need.
5. Skim `DECISIONS.md` for decisions touching this step.
6. State to the owner, in 3–5 lines: which step, what you will produce, what you need from them. Then work.

## 2. Hard rules

1. **Inspect before changing.** Never assume the internals of existing code (including the Zeb-Hazaragi chatbot); read them.
2. **One step at a time.** Do not start the next step or phase before the current Verify/Gate passes, unless the owner approves an exception recorded in `DECISIONS.md`.
3. **Plan is the contract.** The plan's technical choices are researched baselines. To change one, follow the change protocol (`IMPLEMENTATION_PLAN.md` §0.4): problem → research (web search/primary sources) → evidence → `DECISIONS.md` entry → change. If evidence is weak, keep the baseline.
4. **Respect non-negotiables N1–N15** (`IMPLEMENTATION_PLAN.md` §1.1). Especially: immutable original text, tenant/ACL before retrieval, no silent failures, app-generated citations, benchmark before choosing, no fake progress.
5. **Never present unverified things as verified.** If you could not run it, say so. Label unavailable integrations `UNVERIFIED`. Never claim extraction completeness, accuracy, scalability, or production-readiness without test evidence.
6. **No mock functionality reported as done:** no hard-coded answers/citations, fake parser success, placeholder security, TODO-only files.
7. **Tests with every feature.** Run them and report exact commands + real results. Failing tests are reported, not hidden.
8. **Typed interfaces + dependency injection** for parser, normalizer, embedding, vector store, reranker, LLM, OCR. No framework (LangChain/LlamaIndex) by default.
9. **Pin** dependency versions, model revisions, tokenizer/OCR/parser versions. Record every model/library licence in the registry (`IMPLEMENTATION_PLAN.md` Appendix A / `docs/research/`).
10. **Secrets:** never write, request, echo or commit API keys/passwords/tokens. If the owner pastes one, tell them to revoke/rotate it. Use `.env` (gitignored) and `.env.example` (names only). If you find a committed secret in any repo, report it at once.
11. **Real documents are private.** Never commit customer/real documents or model weights; use synthetic/anonymised fixtures. `knowledge_sources/` is gitignored.
12. **Persian/Dari quality is measured, not assumed.** Always report Dari (`fa-AF`) and Iranian Persian (`fa-IR`) results separately. Native-speaker review is a human task.

## 3. Communication with the owner

- Talk to the owner in **Persian (Dari)**, in simple language.
- Anything the owner must do themselves (GitHub, Docker, Vercel, Supabase, API keys, running scripts, Colab/GPU) → write **numbered, small, explicit steps**: where to click/what to type, what they should see, what to do if it fails. Add them to `docs/HUMAN_TASKS.md` (Dari) too.
- Code, commit messages, comments, ADRs, plan documents: **English**. Persian test data, glossary and UI strings stay Persian.
- Ask at most **one** question at a time; propose a default so work is never blocked on a minor choice.
- Be honest about uncertainty and trade-offs; push back constructively when the owner's request conflicts with the non-negotiables.

## 4. Execution environments

Know what you can run yourself and what the owner must run. See `docs/WORKFLOW.md` §4. In short: write scripts you cannot run yourself, hand them to the owner (`RUN-LOCALLY`), and read the pasted output — never invent results.

## 5. Definition of done for a step

Code/docs exist · Verify line passes · tests executed · `PROGRESS.md` updated · step report written (template in `docs/WORKFLOW.md` §6) · any new decision logged in `DECISIONS.md` · no secrets/private data committed.

## 6. Branching

Work on branch `phase-<N>/step-<N.M>-<slug>`; open a PR with the step report; the owner reviews and merges. Never force-push `main`. Small doc-only updates (`PROGRESS.md`) may be committed with the step branch.

## 7. When to stop and ask

Stop and ask the owner if: a gate is failing; a requirement conflicts with a non-negotiable; a licence is unclear or restrictive; a secret/real data would be needed; a destructive action (delete data, rewrite history, drop tables) is required; or the plan appears wrong. Explain the problem, options, and your recommendation.
