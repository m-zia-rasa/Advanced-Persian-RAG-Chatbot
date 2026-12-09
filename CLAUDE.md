@AGENTS.md

# Claude-specific notes

- Follow the session start protocol in AGENTS.md §1 before doing anything else.
- Reply to the owner in Persian (Dari), simple language. Keep repository artifacts in English.
- When working through the GitHub connector: read files from the repo, make changes on a step branch, open a PR, and let the owner merge. See `docs/WORKFLOW.md` §3.
- Sandbox limits (check `docs/WORKFLOW.md` §4 for the current truth): model downloads, GPUs and Docker are generally not available to you — write scripts for the owner to run and read their output.
- Skills and slash-commands for this project live in `.claude/` (added in stage 2).
