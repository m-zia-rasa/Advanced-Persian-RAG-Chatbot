# Project Profile (step 0A.2) — filled 2026-12-09

Every unknown is an explicit **assumption**. "Stated" = given by the owner.

| Item | Answer | Basis |
|---|---|---|
| Dev machine | Windows 11, Dell laptop (model 7400), Intel Core i7 8th gen, 16 GB RAM, 500 GB SSD, **no GPU** | Stated |
| Extra compute | Free Google Colab GPU, used occasionally | Stated |
| LLM approach | Prefers **free hosted models via API key** (Hugging Face, Groq, Google AI Studio; Ollama mentioned) instead of heavy local models. Budget not stated | Stated + Assumption: US$0 for dev; provider-neutral adapter (step 6.1). **To research:** free-tier rate limits, data-use/privacy terms, Dari quality, licence (ADR-008, steps 0.5/6.8) |
| Hosting for dev | Unsure whether the laptop can run everything; prefers testing on a cloud server that behaves like production | Stated |
| Hosting for pilot | Cloud server mirroring production (owner expects customers may avoid buying expensive hardware) | Stated + Assumption: package everything in Docker so the same system can later run in cloud **or** on a customer's own server. Dev stack (Postgres, Redis, MinIO) on the laptop is *probably* feasible; verify in step 1.2. ADR-007 decides with research |
| First pilot tenant | Chosen by Claude (owner: "doesn't matter"): fictional Afghan **online shop** «بازار آنلاین نمونه». A tiny second tenant (e.g. telecom) will be added later for tenant-isolation tests | Decision D-017 |
| Operating model | The system stays unchanged; a customer only adds/replaces documents in a folder (or upload) and the assistant works. Matches Phase 7 (folder sync + admin API) and the Phase 10 gate | Stated |
| Expected users | Not stated. Assume demo/pilot scale; plan baseline 100 concurrent sessions for the load test (step 9.5) | Assumption |
| Sample documents | 6 synthetic documents (2 PDF, 2 DOCX, 2 TXT) prepared in `evals/corpus_synthetic/shop/` (no scanned PDFs yet) | Stated + done |
| Native Dari reviewer / glossary | Owner does not want a glossary or reviewer; only requires that Persian and Dari work without problems | Stated. Decision D-016: tenant glossary stays an optional feature (empty glossary is valid); Dari quality claims are labelled "reviewed by owner only" |
| Question language | Users may ask in Persian **or** Dari | Stated |
| Answer language | Prefer Dari; Persian acceptable | Stated |
| Data residency / privacy | Not stated. Synthetic data only in the pilot; to be asked again before any real customer data or free-tier LLM APIs are used | Assumption |
| Live-data integrations | None in the pilot; such questions must return `requires_live_data` | Assumption |
