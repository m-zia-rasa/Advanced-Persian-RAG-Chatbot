---
name: model-research
description: Protocol for steps tagged RESEARCH - verifying current versions, licences, benchmarks and hardware needs of models/libraries before choosing or changing anything. Use before any technical decision that differs from, or confirms, the reference plan.
---

# model-research

Why: leaderboards and licences change. The reference documents are dated 2026-12-07 and every candidate starts `UNVERIFIED` (`IMPLEMENTATION_PLAN.md` Appendix A).

## Procedure
1. List what must be verified (version/revision, licence text, size/VRAM, languages incl. Persian/Dari evidence, maintenance, known issues).
2. Prefer primary sources: model card, official repo, official docs, paper. Use web search; open the actual page.
3. Check the **exact artifact/revision** you would use. Capture the licence name and any acceptable-use or non-commercial restriction. "Open weights" is not "commercial-OK".
4. Note benchmark caveats (aggregate vs retrieval-only; multiple-choice vs grounded RAG answers).
5. Check whether newer, stronger candidates appeared since 2026-12-07; add them to the shortlist, do not replace silently.
6. Record in `docs/research/<topic>-<YYYY-MM>.md` using `docs/templates/research-note.md`: claim, source URL, date checked, confidence.
7. Update Appendix A status (`VERIFIED <date>` / `UNVERIFIED <reason>` / `REJECTED <reason>`).
8. Any change to the baseline -> `DECISIONS.md` entry (change protocol, plan §0.4). Weak evidence -> keep the baseline.
9. Remember: research narrows the shortlist; **our own benchmark on Persian/Dari data picks the winner**.
