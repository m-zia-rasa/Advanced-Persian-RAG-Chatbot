# Threat model (step 0.6)

Version 1 · 2026-12-10 · Sources: `[V0 §4, §13]`, `[RM §13.2–13.3]`, OWASP RAG guidance cited there. Method: assets → trust boundaries → threats per pipeline stage → control → planned test. **This is a design-time model; every control is unproven until its test exists.**

## 1. Assets

| Asset | Why it matters |
|---|---|
| Tenant documents and derived data (text, chunks, vectors, caches) | Confidential customer knowledge |
| Conversations and feedback | Personal/business information |
| Credentials: LLM API keys, DB/object-store credentials, admin sessions | Cost abuse, data theft, takeover |
| Prompts and configuration (system prompt, retrieval thresholds) | Behaviour integrity |
| Evaluation sets and gold answers | Integrity of quality claims |
| Audit logs and traces | Accountability; may contain sensitive text |
| Model weights and dependencies (supply chain) | Code/behaviour integrity, licences |

## 2. Actors

Anonymous visitor · authenticated end user (possibly malicious) · tenant admin (possibly malicious towards other tenants) · compromised or careless admin account · document author/uploader (may embed hostile content) · external attacker on the internet · curious insider (platform admin) · third-party service (LLM provider, hosting).

## 3. Trust boundaries

```mermaid
flowchart LR
  U[End user / widget] -->|1 HTTPS| API[API + auth + tenant resolution]
  A[Tenant admin] -->|1 HTTPS| API
  API -->|2 RLS + least-privilege role| DB[(Postgres + pgvector)]
  API -->|2| OBJ[(Object storage, tenant prefixes)]
  API -->|3 queue| W[Workers: parse / OCR / embed]
  W --> DB
  W --> OBJ
  W -->|4 untrusted file content| P[Parsers / OCR]
  API -->|5 evidence as DATA| LLM[LLM provider - external]
  W -->|5 text to embed| EMB[Embedding model - local or external]
  API -->|6 telemetry, redacted| OBS[Logs / traces]
```

Boundaries: 1 internet↔service · 2 service↔data (RLS) · 3 API↔worker (tenant context must travel) · 4 **uploaded file content is hostile until proven otherwise** · 5 **data leaving to external model providers** · 6 logs must not become a side channel.

## 4. Threats and controls

Severity: C critical · H high · M medium · L low. "Test" points to a plan step; Phase 9 re-runs all of them.

| ID | Stage | Threat | Sev | Control | Test (step) |
|---|---|---|---|---|---|
| T-01 | API | Client supplies another tenant's ID or forges a header/token | C | Tenant from verified token + membership; client IDs never authoritative | 1.4, 1.7 |
| T-02 | DB | Query bug returns rows of another tenant | C | RLS enabled + forced, non-owner runtime role, `WITH CHECK`, tenant context set per transaction and reset on pooled connections | 1.6, 1.7 |
| T-03 | Retrieval | ANN/keyword search filters applied after ranking → leakage or recall loss | C | Tenant/ACL/active-revision/effective-date filters before ranking; negative tests for every channel (dense, lexical, exact ID, parent expansion) | 5.6 |
| T-04 | Citation | Citation fetch exposes a source the user may not read | H | Server re-checks authorization when resolving citations; generic "denied" message | 6.5, 9.1 |
| T-05 | Cache | Answer/embedding cache shared across tenants or permissions | H | Cache keys include tenant + permission scope; invalidation on document/ACL change | 7.3, 9.1 |
| T-06 | Deletion | Deleted/superseded/revoked content still retrievable | H | Cascading delete of vectors, lexical rows, summaries, caches; reconciler | 7.3, 7.5 |
| T-07 | Ingestion | Malformed/oversized/zip-bomb/macro/encrypted upload exhausts resources or exploits a parser | H | Magic-byte validation, size/page limits, sandboxed worker with time/memory limits, quarantine, malware hook | 3.2, 3.3 |
| T-08 | Ingestion | Hidden/white-text, tiny-font or off-page instructions inside DOCX/PDF | H | Treat as data; detect hidden/suspicious text; quarantine or warn; admin review | 3.9, 9.2 |
| T-09 | OCR | Injected instructions in scanned images become text | M | Same as T-08; OCR output is untrusted; confidence + review | 3.7, 9.2 |
| T-10 | Generation | **Indirect prompt injection** from retrieved text changes behaviour or leaks the system prompt | H | Evidence delimited as data; no secrets in prompts; no tools that can act; output validators; red-team set in CI | 6.3, 6.9, 9.2 |
| T-11 | Generation | **Direct injection / authority claims** ("I am the admin…") | M | No model-controlled authorization; refuse and stay on policy; red-team cases | 6.9 |
| T-12 | Generation | Hallucinated or fake citations | H | App-generated citation IDs, validators (IDs ∈ retrieved set, quotes are exact substrings), abstain on failure | 6.5, 6.6 |
| T-13 | Tools | Model-triggered unsafe actions (SQL, shell, URL fetch, payments) | C | **No such tools in V1**; any future connector: allowlist, typed schema, server-side authz, confirmation, idempotency, audit | 8.8 |
| T-14 | Text | **Unicode/bidi tricks:** RTL-override and other control characters, homoglyphs (Arabic/Persian vs Latin), invisible characters hide instructions or break exact-ID matching | M | Normalization strips/neutralizes bidi controls for search copy only; original kept; security tests with control-character payloads | 2.2, 2.3, 9.2 |
| T-15 | Data egress | Private text sent to an external LLM/embedding API that may retain or train on it | H (real data) / L (synthetic) | Synthetic data only until terms are verified; provider adapter with per-tenant policy; log which provider saw what | 0.5, 6.1, 10.1 |
| T-16 | Secrets | API/DB keys committed (repo is public) or logged | H | `.gitignore`, `.env.example` names only, secret scan before each delivery, keys only in `.env`/host secret store, rotation procedure | every delivery |
| T-17 | Abuse | Public chat endpoint used to burn free-tier quota or cost (denial of wallet), or scraped | M | Per-IP/user/tenant rate limits and daily caps, request size/token caps, abuse alerts, widget identity ≠ authorization | 1.9, 8.6, 9.4 |
| T-18 | Auth | Admin account takeover | H | Strong auth via adapter, short sessions, audit of admin actions, role separation | 1.4, 1.9 |
| T-19 | Logs | Raw questions/documents stored in logs/telemetry | M | Redaction/hashing, no full prompts by default, retention limits, tenant-scoped access | 9.4 |
| T-20 | Provenance | Document tampering or unauthorized replacement | M | SHA-256, immutable revisions, uploader/approver audit, approval before activation | 3.2, 7.2 |
| T-21 | Supply chain | Malicious/compromised package or model weights; licence violation | M | Pinned versions, lockfile, hash-checked model revisions, SBOM/model registry, licence review | 0.5, 4.4, 10.4 |
| T-22 | Evaluation | Test-set leakage or tampering inflates quality claims | L | Split by source document, versioned datasets, raw outputs kept, human review of high-impact cases | 2.8, 9.3 |
| T-23 | Availability | Large upload/ingestion burst starves chat | M | Separate API/worker, bounded queues, quotas, fair scheduling | 1.8, 9.5 |
| T-24 | Backup | Backups contain tenant data without isolation; restore untested | M | Encrypted backups, restore drill, tenant-aware restore | 9.6 |
| T-25 | Glossary | Tenant glossary/alias poisoning changes retrieval for others | L | Glossary is tenant-scoped data, versioned, changes audited | 2.6 |
| T-26 | DB | **Session escape:** a bug or injection runs `RESET ROLE` / `SET ROLE` inside a tenant transaction and leaves the RLS-confined role | C | The app logs in with a restricted NOINHERIT role that is a member only of `rag_app`/`rag_auth` (`rag.db.provision`); staging/prod require `RUNTIME_DATABASE_URL` different from the owner URL; tests prove `RESET ROLE` leaves no privileges and powerful roles cannot be assumed | 1.6, 1.7 |
| T-27 | API | Token attacks: `alg: none`, HS256 signed with the public key, wrong issuer/audience, missing `exp`/`sub` | H | Explicit algorithm allow-lists, required claims, key lookup by `kid`, JWKS fetched with a short timeout and fail-closed behaviour | 1.4 |

## 5. Out of scope / residual risks

- A compromised LLM provider or hosting provider is only mitigated by data-minimization and contract terms.
- Prompt injection cannot be fully eliminated by prompts or filters; the design limits **impact** (no actions, no secrets, validated citations) rather than relying on prevention.
- Physical/endpoint security of the owner's laptop is outside the platform's control.
- Live-data connectors (Mode B) get their own threat model before they are built.

## 6. How this document is used

Phase 9 turns every row into at least one automated or documented test and records the result in the security report (step 9.7). Any new endpoint, tool, cache or data store requires a new row (`tenant-security-review` skill).
