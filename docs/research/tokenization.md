# Research: Persian/Dari tokenization (step 2.5) - 2026-12

Question: which word splitter, and should any stemmer or lemmatiser be used?
Candidates checked: our rules, Hazm 0.12.1, Parsivar 0.2.3.1, Shekar 1.8.0 (newer candidate, not in the reference documents).

## Verified facts

| Claim | Source | Date checked | Confidence | Notes |
|---|---|---|---|---|
| Hazm 0.12.1, MIT, Python >=3.12,<3.14, released 2026-04-01 | https://pypi.org/project/hazm/ | 2026-12-30 | high | brings nltk, python-crfsuite, huggingface-hub |
| Parsivar 0.2.3.1, last commit 2024-01-02, MIT licence file | https://github.com/ICTRC/Parsivar | 2026-12-30 | medium | PyPI declares no licence; the copyright line in LICENSE.txt names "BeRO", not the authors |
| Shekar 1.8.0, MIT, Python >=3.11 | https://pypi.org/project/shekar/ | 2026-12-30 | high | needs onnxruntime |

## Our measurement
`python scripts/compare_tokenizers.py`, Linux, Python 3.12.3, **default settings** of each library.

| | rules (ours) | Hazm | Parsivar | Shekar |
|---|---|---|---|---|
| USSD, URL, SKU, date kept whole | yes (and phone) | none | USSD, URL, SKU, date | none |
| Own normaliser alters identifiers | no | yes (`A54` -> `A ۵۴`) | yes (URL split, digits converted) | yes (`A54` -> `A۵۴`, `www` -> `ww`) |
| Stemmer: negation pairs merged (of 6) | - | 0 | 3 | 0 |
| Lemmatiser: negation pairs merged (of 6) | - | 3 | (same function) | 5 |
| `موتر` (car) reduced to `مو` (hair) | - | yes | yes | no |

Hazm's stemmer also cut `دفتر`, `دختر`, `بهتر`, `نان`, `نام`, `ایران`, `مهمان`, `افغانستان`.
Word boundaries, Hazm adapter vs our rules, on the two synthetic TXT files: 433 tokens, **0 lines differ**.

Licence summary: Hazm, Shekar MIT. Parsivar MIT file with the caveat above. None is shipped with the platform.
Caveats: small synthetic data; default settings only (options may change the library results); no retrieval benchmark yet; no real Dari documents; not yet run on Windows.

## Recommendation
- Default splitter: **our rules**. Hazm gave the same words on our data and adds dependencies.
- **No stemming and no lemmatisation.** All lemmatisers tested merge a verb with its negation.
- Hazm stays available behind `Segmenter` (`HazmSegmenter`) for the retrieval benchmark (steps 2.8, 4.x).
- Appendix A status: Hazm VERIFIED 2026-12-30, not adopted.

## Known limits
`می شود` and `نمی شود` typed with a space still share the token `شود`; lexical search alone cannot enforce negation (the answer stage must read the sentence).
