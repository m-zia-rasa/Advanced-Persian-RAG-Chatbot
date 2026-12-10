# .claude/
Project kit for Claude (skills, slash-commands, permissions).
- `skills/` - reusable expertise loaded when relevant (step runner, Persian/Dari text, evaluation, security review, model research, ingestion quality).
- `commands/` - slash-commands: /next-step, /step-report, /phase-gate, /research, /log-decision, /human-guide, /security-review.
- `settings.json` - conservative permissions; applies to Claude Code only (the chat app ignores it). It blocks reading `.env`, secrets and real documents, force-push, and `rm -rf`.
Edit the allow-list only through a `DECISIONS.md` entry.
