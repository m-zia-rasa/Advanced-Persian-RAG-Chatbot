---
name: persian-dari-text
description: Rules and test matrix for handling Persian and Afghan Dari text (normalization, ZWNJ, digits, diacritics, Dari glossary, mixed scripts, output style). Use when writing or reviewing any code, prompt, test or data that processes Persian/Dari text.
---

# persian-dari-text

Authoritative spec: `docs/reference/IMPLEMENTATION_PLAN.v0.md` §6 and `02_roadmap.extracted.md` §6.

## Never
- Overwrite original text. Keep original + retrieval-normalized + token field; keep offsets back to source.
- Globally remove ZWNJ (نیم‌فاصله), diacritics, tatweel, or stop-words; never aggressively stem by default.
- Alter phone numbers, USSD strings, SKUs, dates, money, product codes, URLs, emails.
- Convert Dari output silently into Iranian Persian (or the reverse). Follow tenant/user locale.
- Treat a combined Dari+Persian score as proof of Dari quality.

## Always
- Version every normalizer (`NormalizerSpec`); same input + spec -> identical output.
- Keep each transform independently switchable and tested.
- Index extra search *variants* (Yeh/Kaf, ZWNJ/space, digit forms) instead of destroying the original.
- Preserve Arabic quotations and Latin terms verbatim in evidence text.
- Keep tenant glossaries (Dari/Persian variants, aliases, brand names, misspellings) as data, curated with native speakers. Seed pairs are only seeds.
- Test negation, exceptions, conditions, deadlines: normalization must never flip meaning.

## Minimum test matrix (every normalization change)
| Family | Examples |
|---|---|
| Letters | ي/ی, ك/ک, Arabic vs Persian punctuation |
| Half-space | می‌شود / میشود / می شود |
| Digits | ۱۲۳ / ١٢٣ / 123, leading zeros, USSD `*123#` |
| Dari vocabulary | موتر/خودرو, شفاخانه/بیمارستان, پوهنتون/دانشگاه (seed examples) |
| Mixed | Persian with English model names, Arabic quotes, URLs |
| Semantics | negation and exception sentences stay intact |
