# Phase report: 2 - Persian/Dari language engine and evaluation harness

- **Date:** 2026-12-30 · **Decision:** PASS - owner approved on 2026-12-31 (owner's checks passed, CI green on 59e9581)
- **Gate 2:** original text never modified; normalization deterministic + versioned; tests show no meaning reversal; harness can score candidate models on fixed queries.
- **Steps completed:** 2.1-2.9 (2.1-2.6 confirmed by the owner's runs and CI; 2.7-2.9 verified in the sandbox)

| Gate condition | Evidence | Met? |
|---|---|---|
| Original text never modified | `test_original_is_untouched_and_result_is_immutable`, offset tests, Arabic quotation verbatim test | Yes |
| Deterministic and versioned | `spec_id`, pinned-behaviour test, same output under different hash seeds | Yes |
| No meaning reversal | negation and lookalike tests (`test_persian_tokenization.py`); no stemming, no stop-word removal | Yes, for the listed cases |
| Harness scores candidates on fixed queries | `Retriever` interface, `scripts/evaluate.py`, committed report reproduced byte for byte by a test | Yes |

## Baseline (`evals/reports/baseline-lexical.md`)
BM25 over normalized words, 47 scored cases, 43 reference sections: recall@1 0.49, recall@5 0.86, MRR@10 0.76, nDCG@10 0.78.
This is a floor to compare real models with, not a quality claim.

## Known gaps
1. Data is synthetic and small; cases are drafts; Dari is reviewed by the owner only (D-016). Only 6 `fa-IR` cases.
2. No seed glossary word occurs in the 50 questions, so the glossary variant scores the same. Its benefit is **unmeasured**.
3. Reference sections were prepared by hand/script (`units.jsonl`); PDF text extraction swaps lam-alef (see the corpus `FACTS.md`), which step 3.6/3.9 must handle.
4. Ezafe (`خانه‌ی`), attached plurals and hyphenated Latin words are not matched.
5. The language guess is a rule of thumb; it never blocks a question.
6. The chatbot does not answer yet: retrieval models are Phase 4, answers Phase 6.

## Carried forward (owner requirements, D-047)
The bot must answer whatever words the user chooses - the glossary never gates an answer; only missing evidence may lead to "not found". Answers prefer Dari words. The glossary grows later.

**Next allowed phase:** Phase 3 (document ingestion, parsing, OCR, quality control) after the gate is confirmed.
