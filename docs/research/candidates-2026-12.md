# Research: candidate models, tools, licences and free-tier terms — 2026-12

Step 0.5 · checked **2026-12-10** by web search (standard mode). Method: `.claude/skills/model-research`. Confidence: **high** = primary source (official docs, paper, licence/terms page); **med** = reputable secondary/listing; **low** = single third-party page.
**This pass is deliberately partial:** it verified the facts that can change the plan (licences, free-tier data terms, limits, newer candidates). Everything not listed as verified stays `UNVERIFIED` with a reason and a step where it will be verified at point of use.

## 1. Results that matter most

| # | Finding | Impact |
|---|---|---|
| 1 | **PyMuPDF is AGPL-3.0** (commercial licence from Artifex). AGPL applies to network services: using it in a hosted product means complying with AGPL (offering source) or buying a commercial licence. | Do **not** make PyMuPDF a production dependency by default. Keep it only as an experiment/benchmark tool. Add permissive extractors to the benchmark: **pypdfium2** (Apache-2.0 / BSD-3), **pdfminer.six** and **pdfplumber** (MIT). See D-024. |
| 2 | **Gemini API unpaid quota:** Google uses submitted content and responses to improve products, human reviewers may read it, and the terms say not to submit sensitive, confidential or personal information. Paid quota is not used for improvement. | Free Gemini = **synthetic/public data only**. Real customer documents/questions need paid quota or another provider. See D-025. |
| 3 | **Groq free tier:** no card; limits are per organisation and per model; example limit quoted for one model: 30 requests/min, 1,000 requests/day, **8,000 tokens/min**, 200,000 tokens/day; Services Agreement says no training on inputs/outputs unless the customer permits; inference data not retained by default (up to 30 days for reliability/abuse), Zero Data Retention available to all customers. | Better privacy terms than Gemini free, but the token budget is tiny: **estimate (mine):** a RAG prompt of ~3–4K tokens allows only ~2 requests/minute. Free tiers cannot demonstrate 100 concurrent sessions (A-07). Check live limits page before use. |
| 4 | **Supabase Free plan:** 500 MB database, shared CPU / 500 MB RAM, 1 GB file storage, 50 MB max upload, **paused after 1 week of inactivity**, max 2 active projects, no automatic backups/PITR. Pro: from $25/month, 8 GB disk, daily backups, never paused. | Fine for development demos; weak for a pilot (pausing, no backups). **Estimate (mine):** a 1024-dim float32 vector is ~4 KB, so ~100k chunks ≈ 0.4 GB for raw vectors alone (before index/text/metadata) — near the 500 MB cap; 2560-dim vectors are ~10 KB each. pgvector availability on Supabase was **not re-verified** today. Input to ADR-007. |
| 5 | **Persian-specific embedding models exist and are benchmarked on Persian RAG-style tasks:** *Hakim* (Sharif/MCINEXT; FaMTEB, designed for chatbot/RAG), *Tooka-SBERT-V2 Large/Small* (PartAI; PTEB average 70.54 / 69.49 per the paper). FaMTEB = 63 datasets, 7 tasks (ACL 2025). | Add Hakim and Tooka-SBERT-V2 to the embedding benchmark. They are trained on Iranian Persian; **Dari performance is unknown** — our own Dari-tagged queries decide. Licences not verified. |
| 6 | **Newer multilingual embedding families:** *F2LLM-v2* (arXiv 2603.19223, March 2026; sizes 80M–14B, 200+ languages; Persian shown on its leaderboard chart); *Octen-Embedding* (Apache-2.0 fine-tune of Qwen3-Embedding; claimed RTEB leader Jan 2026 — English/multilingual retrieval, Persian not evidenced). | Keep F2LLM-v2 (small sizes, e.g. 0.6B–1.7B, are CPU/Colab-friendly) and add Octen as optional. Verify licences on model cards before running. |
| 7 | **Qwen3-Embedding / Qwen3-Reranker:** sizes 0.6B/4B/8B, **Apache-2.0** (technical report). | Confirmed; the 0.6B pair is the realistic option for the laptop/Colab. |
| 8 | **BGE-M3: MIT** (vendor docs). multilingual-e5-small is MIT (third-party listing); `bge-reranker-base/large` MIT. | Safe from a licence view; e5-large-instruct and bge-reranker-v2-m3 cards still to confirm. |
| 9 | **EmbeddingGemma-300M:** licence is **Gemma Terms of Use** (gated, acknowledge on download, prohibited-use policy), 2K-token input, 768 dims (MRL 512/256/128), float16 not supported (use float32/bfloat16). | Usable only if Gemma terms fit the intended commercial use; review before adoption. |
| 10 | **OCR for Persian is unclear:** official PP-OCRv5 multilingual page lists 37 languages (Arabic-script entry not confirmed by me); PaddleOCR-VL claims 109 languages incl. Arabic; third-party ONNX conversion says Arabic/Urdu/Persian are still **v3** models; another third-party package lists `fa` under PP-OCRv5 and mentions a newer **PP-OCRv6**. | Treat Persian OCR support as unproven; benchmark on our own scans (step 3.8). Check PP-OCRv6 and PaddleOCR-VL. |
| 11 | **Docling MIT**, pdfplumber **MIT** (v0.11.10, June 2026), pypdf BSD-3. | Permissive PDF/structure options for step 3.5/3.6. |

## 2. Candidate registry — status after this pass

Status values: `VERIFIED <topic>` · `PARTIAL` · `UNVERIFIED <reason → step>` · `FLAG` (problem found).

| Role | Candidate | Status | What was checked / source (all 2026-12-10) | Confidence |
|---|---|---|---|---|
| Embedding | Qwen3-Embedding 0.6B/4B/8B | VERIFIED licence (Apache-2.0), sizes | arXiv 2506.05176 (Qwen3 Embedding technical report) | high |
| Embedding | F2LLM-v2 (80M–14B) | PARTIAL | arXiv 2603.19223 (exists, March 2026, 200+ languages, Persian on its chart); licence of each size **not checked → 4.4** | high / n.a. |
| Embedding | Octen-Embedding (0.6B/4B/8B) | PARTIAL | HF model card text: Apache-2.0, fine-tuned from Qwen3-Embedding; RTEB claim from card; Persian not evidenced → 4.7 | med |
| Embedding | Hakim (Persian) | PARTIAL | arXiv 2505.08435 (FaMTEB results, RAG/chatbot focus); **licence not checked → 4.4** | high / n.a. |
| Embedding | Tooka-SBERT-V2 Large/Small (PartAI) | PARTIAL | IJCNLP 2025 findings paper (PTEB 70.54 / 69.49); **licence not checked → 4.4** | high / n.a. |
| Embedding | BAAI/bge-m3 | VERIFIED licence (MIT) | NVIDIA NIM model page quoting terms | med-high |
| Embedding | multilingual-e5-large-instruct | UNVERIFIED (card not opened; e5 family listed as MIT by a third party) → 4.4 | | low |
| Embedding | google/embeddinggemma-300m | VERIFIED terms (Gemma Terms of Use, gated), 768 dims, 2K ctx | HF/ai.google.dev model card text | high |
| Embedding | Jina embeddings v5 text-small | UNVERIFIED (reference docs say CC-BY-NC-4.0; not re-checked) — treat as **not commercial-OK** → 4.4 | | n.a. |
| Embedding | Cloud API (e.g. Gemini embedding) | FLAG terms | Unpaid Gemini quota is used for product improvement; private data not allowed (see §1 #2) | high |
| Reranker | Qwen3-Reranker 0.6B/4B/8B | VERIFIED licence (Apache-2.0) | same technical report | high |
| Reranker | bge-reranker-v2-m3 | UNVERIFIED licence (base/large are MIT; v2-m3 card not opened) → 5.9 | | low |
| LLM | Qwen3 Instruct family | UNVERIFIED (licence/size/Dari quality not checked; newer generations may exist) → 6.1, 6.8 | | n.a. |
| LLM (API) | Gemini API free/unpaid | FLAG terms (data used for improvement; human review) | ai.google.dev/terms, effective 2026-03-23 | high |
| LLM (API) | Groq free | VERIFIED terms (no training, ≤30-day logs, ZDR available) and example limits (verify live) | console.groq.com docs + tracker verified 2026-10-18 | med-high |
| LLM (API) | Hugging Face inference | UNVERIFIED (not checked) → 6.1 | | n.a. |
| PDF | PyMuPDF | **FLAG — AGPL-3.0** (commercial licence available) | Artifex/PyMuPDF docs, PyPI | high |
| PDF | pypdfium2 | VERIFIED licence (Apache-2.0 / BSD-3-Clause; PDFium BSD-style) | project licence text, third-party SBOM page | med-high |
| PDF | pdfminer.six / pdfplumber | VERIFIED licence (MIT); pdfplumber v0.11.10 (June 2026) | FOSSA package page | med-high |
| Structure | Docling | PARTIAL: MIT per a package directory; Persian/RTL behaviour untested → 3.5 | | med |
| Structure | python-docx | UNVERIFIED (not checked; MIT expected) → 3.5 | | n.a. |
| OCR | PaddleOCR PP-OCRv5 / PaddleOCR-VL / PP-OCRv6 | UNVERIFIED Persian support (conflicting sources) → 3.7, 3.8 | see §1 #10 | low |
| NLP | Hazm | UNVERIFIED (licence/maintenance not checked) → 2.5; `pip download hazm` works in the sandbox (0.12.1) | | n.a. |
| Database | pgvector (HNSW/IVFFlat) | UNVERIFIED current version → 1.2, 4.6 | | n.a. |
| Hosting | Supabase Free / Pro | VERIFIED plan limits (see §1 #4); pgvector support not re-verified | supabase.com/pricing | high |
| Hosting | Vercel / other clouds | UNVERIFIED → 0.7 (ADR-007) | | n.a. |
| Observability | OpenTelemetry, Phoenix, Langfuse | UNVERIFIED → 9.4 | | n.a. |
| Evaluation | Ragas | UNVERIFIED → 5.11, 9.3 | | n.a. |
| Serving | Ollama / llama.cpp / vLLM / SGLang | UNVERIFIED → 6.1 | | n.a. |
| Load | k6 / Locust | UNVERIFIED → 9.5 | | n.a. |

## 3. Benchmark naming caveat

"PTEB" refers to (a) PartAI's *Persian* Text Embedding Benchmark and leaderboard (used by Tooka-SBERT), and (b) a separate 2025 paper with the same acronym about paraphrased MTEB. Reference documents [RM][V0] cite per-task Persian numbers; always cite which one. FaMTEB (63 datasets, 7 tasks, includes chatbot/RAG tasks) is the better-documented Persian benchmark. None of them measures **Afghan Dari** — our `fa-AF` queries do.

## 4. Open items for later steps

- 4.4: licences for F2LLM-v2 sizes, Hakim, Tooka-SBERT-V2, Octen, e5-large-instruct, Jina v5; pin exact revisions.
- 5.9: bge-reranker-v2-m3 licence; Qwen3-Reranker-0.6B on CPU/Colab speed.
- 6.1/6.8: current free-tier model lists, limits and Dari quality for Gemini, Groq, Hugging Face; Qwen3 and newer open LLMs; re-read terms before any non-synthetic data.
- 3.6/3.8: run pypdfium2, pdfminer.six/pdfplumber, Docling and (benchmark-only) PyMuPDF on `evals/corpus_synthetic/shop/PDF/` and on the owner's real PDFs.
- 0.7: Supabase pgvector support, pooler behaviour with transaction-local tenant settings, free-tier pause/backup limits vs a cloud VM with Docker.

## 5. Infrastructure images and licences (step 1.2, checked 2026-12-12)

| Item | Finding | Confidence |
|---|---|---|
| MinIO Community Edition | Maintenance mode announced 2025-12-03; no official Docker images/binaries since Oct 2025 (source-only, AGPLv3); repository archived 2026-04-25; admin UI/OIDC removed from CE in May 2025 | med-high (several independent write-ups + the repo README) |
| SeaweedFS | Apache-2.0, Go, one `weed server` process can run all parts; strict S3 parity must be tested | med |
| RustFS | Apache-2.0, Rust; described as alpha / long release-candidate phase | med |
| Garage | AGPLv3, v2.3.0 (Apr 2026), designed for 3+ nodes; single node needs `layout assign/apply` | med |
| Redis | ≤7.2 BSD-3; 7.4–7.8 RSALv2/SSPLv1; ≥8 RSALv2/SSPLv1/AGPLv3 | high (redis.io licence page) |
| Valkey | BSD-3-Clause fork, Redis-protocol compatible; latest 9.2.2 per git tags | med-high |
| pgvector | 1.0.0 released 2026-12-08 (iterative HNSW scans on by default, IVFFlat default probes changed, Postgres 13/14 dropped); 0.8.7 on 2026-10-01; official image `pgvector/pgvector` is tagged per Postgres major (e.g. `0.8.x-pg18`) | high (PGXN changelog), image tag for 0.8.7 not individually confirmed |
| PostgreSQL | 18.7 current in the 18 line; 19.0 tagged | med (git tags) |
| PG18 Docker layout | data lives under `/var/lib/postgresql/18/docker`; mount the volume at `/var/lib/postgresql` | med (image layer listing) |

Sources: https://dev.to/rosgluk/minio-ce-in-2026-retired-upstream-source-only-and-what-to-use-1k02 · https://itsfoss.com/news/minio-moves-away-from-open-source/ · https://dev.to/productimpossible/self-hosted-s3-after-minio-lightweight-alternatives-for-2026-2jl0 · https://www.ssdnodes.com/learn/self-hosted-minio-alternatives · https://redis.io/community/licenses/ · https://www.ovhcloud.com/en-gb/public-cloud/uc-public-cloud-best-open-source-alternative-to-redis/ · https://pgxn.org/dist/vector/1.0.0/CHANGELOG.html · https://hub.docker.com/hardened-images/catalog/dhi/pgvector/images · `git ls-remote --tags` of valkey-io/valkey, pgvector/pgvector, postgres/postgres.

## 6. Sources (URLs as returned by search)

- Qwen3 Embedding report: https://arxiv.org/abs/2506.05176
- F2LLM-v2: https://arxiv.org/abs/2603.19223 · Hakim: https://arxiv.org/abs/2505.08435 · FaMTEB: https://arxiv.org/abs/2502.11571 · Tooka-SBERT: https://preview.aclanthology.org/ingest-ijcnlp-aacl/2025.findings-ijcnlp.147.pdf · PTEB leaderboard listing: https://benchmarklist.com/benchmarks/pteb/
- Octen-Embedding card (GGUF mirror): https://huggingface.co/seamon67/Octen-Embedding-4B-GGUF
- BGE-M3 terms (NVIDIA docs): https://docs.api.nvidia.com/nim/reference/baai-bge-m3.md
- EmbeddingGemma card: https://ai.google.dev/gemma/docs/embeddinggemma/model_card
- Gemini API terms: https://ai.google.dev/terms
- Groq data/limits: https://console.groq.com/docs/your-data.md · https://www.developersdigest.tech/models/free-api/groq
- PyMuPDF licence: https://pymupdf.readthedocs.io/en/latest/about.html · https://pypi.org/project/pymupdf/ · MuPDF licensing note: https://ghostscript.com/~robin/mupdf_explored/mupdf_exploredse2.html
- pypdfium2 / pdfplumber licences: https://github.com/Query-farm/vgi-pdf · https://fossa.com/packages/pypi/pdfplumber/ · https://exa.ai/exapedia/python-pdf-libraries.md
- PaddleOCR: https://paddlepaddle.github.io/PaddleOCR/main/en/version3.x/algorithm/PP-OCRv5/PP-OCRv5_multi_languages.html · https://huggingface.co/monkt/paddleocr-onnx · https://pypi.org/project/ncnn-ocr/0.1.0/
- Supabase pricing: https://supabase.com/pricing
