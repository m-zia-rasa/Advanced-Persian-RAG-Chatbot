---
name: rag-evaluation
description: How to build, version, run and report evaluation for the RAG platform (datasets, metrics, ablations, calibration, Dari vs Persian splits). Use for any benchmark, model comparison, threshold calibration, or quality claim.
---

# rag-evaluation

Spec: `v0 §16`, `RM §14`. Dataset schema: `docs/templates/eval-case.schema.json`.

## Rules
- A quality claim without a dataset version, metric values, and a baseline is not a claim.
- Fixed dataset + fixed corpus + fixed chunks + fixed queries when comparing candidates. Change one variable at a time.
- Split by source document (not random paraphrases) to avoid leakage.
- Always report `fa-AF` (Dari) and `fa-IR` separately, plus by category (faq, exact-id, table, compound, unanswerable, conflicting/stale, multilingual, multi-turn, security).
- Size ladder: 30-50 (Phase 0) -> >=150 (Phase 4) -> 300-500 (pilot gate).
- Human review is the authority; LLM-as-judge (e.g. Ragas) is a diagnostic, pinned to a model version and checked on a hand-reviewed sample.
- Never invent numbers. Benchmarks that need GPUs run as `RUN-LOCALLY`; analyse the pasted/committed raw output.

## Metrics
Retrieval: Recall@5/10, Precision@K, MRR@10, nDCG@10, exact-identifier recall, ACL-safe recall.
Generation: correctness, faithfulness, citation precision/recall, unsupported-claim rate, abstention accuracy, false-abstention rate, partial-answer completeness.
System: p50/p95/p99, TTFT, throughput, tokens, cost/answer, memory.

## Report format (`evals/reports/<name>-<date>.md`)
Dataset version · code commit · model/revision pins · config · results table (overall, per language, per category) · error analysis (top failure patterns with example IDs) · decision and what it does NOT prove.
