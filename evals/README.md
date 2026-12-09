# evals/
- `datasets/*.jsonl` - evaluation cases, one JSON object per line; schema: `docs/templates/eval-case.schema.json`. `example.jsonl` shows the format (synthetic).
- `corpus_synthetic/` - small synthetic/anonymised documents the seed set refers to (step 0.4). **Never put real customer documents here.**
- `reports/` - benchmark and ablation reports (`<name>-<date>.md`), raw outputs in `reports/raw/`.
Size ladder: 30-50 (Phase 0) -> >=150 (Phase 4) -> 300-500 (pilot gate). Always report `fa-AF` and `fa-IR` separately.
