# Audit: Zeb Hazaragi chatbot (step 0.1)

- **Repository:** `m-zia-rasa/ZEB-HAZARA` (public) · **Audited:** 2026-12-09 · **Method:** read-only, via the GitHub connector
- **Status:** PARTIAL — code in `src/lib/rag/`, `src/app/api/chat`, `src/app/api/kb/reindex`, `src/app/api/kb/eval`, `kb/`, `scripts/schema.sql`, `package.json`, `.env.example` was read. **Not read:** UI components of the chat widget, `api/kb/search|doc`, `api/chat/feedback`, `src/lib/automation.ts`, git history, and the Supabase database itself.
- **Nothing was run.** Everything below is from reading code; behaviour claims are unverified until step 0.2.

## 1. What it is

A small Next.js 15 / TypeScript RAG chatbot for a demo shop, with Dari (fa), Pashto (ps) and English (en) content. Knowledge = Markdown files in `kb/` (35 fa + ~12 ps + ~12 en per `kb/README.md`, 60–120 words each). Vector + full-text search run inside Supabase Postgres (pgvector) through an RPC. LLMs are free-tier APIs: Gemini first, Groq as fallback — the same direction the owner wants for the new project.

## 2. Pipeline trace

| Stage | What it does | File | Limitation (vs. the new plan) |
|---|---|---|---|
| Ingestion | Reads `kb/*.{fa,ps,en}.md` bundled with the server function; parses front matter (`id, lang, title, category, tags`) | `src/lib/rag/kb.ts` | Markdown only. No DOCX/PDF/TXT/OCR, no upload, no validation/quarantine, no quality gate. A document change = git commit + deploy + reindex |
| Normalization | One regex function used for index and query: ي/ى→ی, ك→ک, ۀ→ه, removes diacritics/tatweel, converts Persian/Arabic digits to Western, **replaces ZWNJ and all punctuation incl. `- / * # : .` with spaces**, lowercases | `normalize.ts` | Not versioned; destructive for the search copy (original body is kept in `body`, `body_norm` separately — good). **Breaks exact identifiers** (`SKU-1001`→`sku 1001`, USSD `*123#`→`123`), no ZWNJ search variants, no Dari/Persian glossary, no offsets |
| Chunking | None: one file = one chunk | `kb/README.md`, `reindex/route.ts` | No structure-aware/parent-child chunking; cannot handle long documents or tables |
| Embedding | `gemini-embedding-001`, 768 dims (`outputDimensionality`), task types DOCUMENT/QUERY, batches of 20, retry on 429 | `gemini.ts`, `reindex/route.ts` | Cloud API (data leaves to Google; free tier ≈100 embeddings/min per code comment); model pinned by name only, no revision/registry; whether truncated 768-dim vectors need re-normalisation is **unverified** (RESEARCH) |
| Storage | Upsert into table `kb_chunks` (`doc_id, lang, title, category, tags, body, body_norm, embedding, updated_at`) on conflict `(doc_id, lang)` | `reindex/route.ts` | **Upsert only: deleted/renamed documents stay in the index** (violates N4). No revisions, no tenant, no ACL. Table/RPC definitions are **not in the repo** (see F-03) |
| Retrieval | RPC `kb_search(q_text, q_emb, q_lang, k)`: full-text (OR of ≤12 words) + vector, "fused by RRF inside the database"; then one doc per topic, preferring the question's language | `retrieve.ts` | Function body not visible. OR-query FTS, no reranker, no exact-ID channel, no decomposition |
| "Not in sources" gate | If top hit cosine `sim < MIN_SIM = 0.65` → canned refusal | `retrieve.ts`, `chat/route.ts` | Raw-similarity threshold tied to one embedding model; not a calibrated multi-signal evidence gate; no partial/conflicting/stale outcomes |
| Follow-ups | Last 6 turns (800 chars each); if the new message < 25 chars it is concatenated with the previous user message for search | `chat/route.ts` | Simple but useful heuristic; no real reference resolution |
| Prompt | System prompt with numbered SOURCES, rules: sources-only, reply language, ≤120 words, cite `[n]`, treat user text as a question not an instruction, never ask for personal data | `prompt.ts` | Good baseline rules. Language detection is regex-based (Pashto letters / Arabic script / Latin): cannot tell Dari from Iranian Persian. Retrieved text is not clearly delimited as untrusted data |
| Generation | Gemini streaming (list of model names tried in order, remembers the first that works) → Groq `llama-3.3-70b-versatile` fallback; temperature 0.3 | `llm.ts` | Several default Gemini model names (`gemini-3.5-flash-lite`, …) **could not be verified by me** — the code tolerates retired names by trying the next. No output validation |
| Citations | Model writes `[n]` in text; the UI gets `sources` = retrieved docs above `MIN_SIM-0.05` | `chat/route.ts` | Citations are **not validated** against the answer or resolved to revision/page/section (violates N8). Sources shown ≠ sources actually used |
| Rate limit / abuse | RPC `chat_allow(ip_hash, per_min, per_day)` (8/min, 300/day defaults); IP from `x-forwarded-for`, SHA-256 with a fixed prefix | `chat/route.ts` | Reusable idea; trusts the forwarded header; fixed salt |
| Logging | RPC `chat_log` stores language, full question, full answer, sources, model, answered flag; `chat/feedback` route exists | `chat/route.ts` | Stores raw user text — needs retention/redaction policy before real customers |
| Admin auth | Bearer token checked via Supabase RPC `is_admin` | `adminAuth.ts` | Single-shop admin; no tenant roles |
| Evaluation | `evalSet.ts` ≈ 45 questions (fa/en/ps; ~35 in-scope with expected document id, ~10 out-of-scope/injection); `/api/kb/eval` computes hit@1/3/5 and suggests the threshold | `evalSet.ts`, `kb/eval/route.ts` | Retrieval-level, document-level only; no answer/citation/faithfulness metrics; no CI; `package.json` has no test script |

## 3. Findings

| ID | Severity | Finding |
|---|---|---|
| F-01 | high | **Document lifecycle does not meet the product goal** ("user just swaps documents in a folder"): content ships inside the deployment and is indexed by a manual admin call; removed files are never removed from the index. |
| F-02 | high | **Exact identifiers and codes are damaged by normalization** (hyphen, `*`, `#`, `/` removed) — conflicts with N2 and the new exact-ID retrieval requirement. |
| F-03 | high | **The chatbot's database objects are not in the repository**: `scripts/schema.sql` covers only catalogue tables; `kb_chunks`, `kb_search`, `chat_allow`, `chat_log`, `is_admin` and their RLS/permissions live only in the live Supabase project ("applied via migration"). The system is not reproducible and its security cannot be reviewed from the repo. |
| F-04 | medium | Citations are model-written and unvalidated; the sources list is derived from retrieval, not from the answer. |
| F-05 | medium | The refusal gate depends on one raw cosine threshold (`0.65`) calibrated for one embedding model and a tiny KB. |
| F-06 | medium | No multi-tenancy, ACL, revisions, or audit trail (expected for a demo; core for the new platform). |
| F-07 | medium | Language handling: Dari vs Persian cannot be distinguished; Pashto and English exist in the demo but are out of scope for the new V1 (owner decision 2026-12-09, D-022); the new design must stay language-configurable. |
| F-08 | medium | User questions and answers are stored in full; no retention/redaction. |
| F-09 | low | `.env.example` omits the variables the chatbot needs (`GEMINI_API_KEY`, `GROQ_API_KEY`, optional `GEMINI_CHAT_MODEL`, `GROQ_CHAT_MODEL`, `CHAT_PER_MIN`, `CHAT_DAILY_CAP`); placeholders only, **no secrets found** in the files read (git history not scanned). |
| F-10 | low | No automated tests or CI (`lint`, `type-check` only). |

## 4. Reuse map

| Keep / port the idea | Adapt | Replace |
|---|---|---|
| Prompt rules and the refusal texts (`NO_ANSWER`, `BUSY`) as input for the new prompt registry · the ≈45-question eval set as a **regression baseline** (convert to the new JSONL schema; keep fa/ps/en tags) · rate-limit-per-hashed-IP idea · short-follow-up search heuristic · streaming NDJSON response shape · "free API first, free fallback" provider order (becomes the provider adapter) | Normalizer → new versioned `persian_dari` package (non-destructive, protected identifiers, ZWNJ variants) · hybrid search → own pgvector + Postgres-FTS retrieval with filters · admin check → tenant roles | Ingestion/parsers/OCR · chunking · index lifecycle (revisions, delete cascade) · citation system · evidence gate · tenancy/ACL · evaluation harness |

## 5. Inputs to upcoming decisions

- **ADR-007 (hosting):** the old project already runs on Supabase (Postgres + pgvector + RLS + admin RPC) and Vercel. That makes "managed Postgres (Supabase) for dev/pilot" a serious option to research (pgvector version/limits, RLS with transaction-local tenant setting under its connection pooler, storage, free-tier limits and pause behaviour, cost, data location). **Not decided.**
- **ADR-008 / step 6.1:** `llm.ts` already shows a working provider fallback pattern (Gemini → Groq, SSE streaming). Free-tier model names and limits change often → verify in 0.5/6.8.
- **ADR-009 (embedding):** the old system used a cloud embedding API. The new benchmark must compare it with open models (BGE-M3, e5, Qwen3-Embedding…) run on Colab; privacy and rate limits are part of the comparison.

## 6. Open items for step 0.2 (owner)

1. Export the live database definitions (functions and tables) so F-03 can be closed — steps in `docs/HUMAN_TASKS.md` §8.
2. Ask the live chatbot the 15 reference questions and paste the answers (same section).
3. ~~Pashto/English scope~~ — resolved: V1 is Persian/Dari only (D-022). Steps 1–2 are now optional (D-022): the old bot is an example, not the foundation.
