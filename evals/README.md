# evals/
- `datasets/*.jsonl` - evaluation cases, one JSON object per line; schema: `docs/templates/eval-case.schema.json`. `example.jsonl` shows the format (synthetic).
- `corpus_synthetic/` - small synthetic/anonymised documents the seed set refers to (step 0.4). **Never put real customer documents here.**
- `reports/` - benchmark and ablation reports (`<name>-<date>.md`), raw outputs in `reports/raw/`.
Size ladder: 30-50 (Phase 0) -> >=150 (Phase 4) -> 300-500 (pilot gate). Always report `fa-AF` and `fa-IR` separately.
- `corpus_synthetic/shop/units.jsonl` - section-level reference text used until the parsers of Phase 3 exist.
- Run the baselines: `python scripts/evaluate.py --out evals/reports/baseline-lexical.md`. A test requires the committed report to match; regenerate it when normalization or the data change.
