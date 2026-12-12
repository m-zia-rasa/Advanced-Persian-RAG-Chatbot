# packages/

Python source root (`package-dir` in `pyproject.toml`; `pythonpath` in pytest/mypy).

- `rag/` — the platform. Subpackages are added step by step: `rag.core` exists (settings); later `tenancy`, `ingestion`, `chunking`, `indexing`, `retrieval`, `generation`, `conversations`, `integrations`, `evaluation`, `observability`, plus `api` and `worker` entry modules (D-026).
- `persian_dari/` — standalone Persian/Dari language engine (Phase 2); must not import `rag`.

Rule: packages depend only "downwards"; provider SDKs (parsers, OCR, models, auth) are imported only inside adapter modules.
