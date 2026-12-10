---
name: tenant-security-review
description: Checklist for tenant isolation, access control, prompt injection, deletion, caching and secrets. Apply to any change touching users, tenants, documents, retrieval, answers, uploads, caches, logs or APIs.
---

# tenant-security-review

Spec: `v0 §4, §13`, `RM §13`. Threat model: `docs/security/threat-model.md` (after step 0.6).

Answer each item (Yes / No / N/A with reason) in the step report:

1. Is the tenant derived from verified server-side identity (never request body/header)?
2. Do queries filter by tenant + ACL + active revision + effective date **before** ranking? Is RLS enabled/forced for new tables, with USING and WITH CHECK?
3. Do background jobs, caches, object-storage paths, logs and metrics carry and respect tenant scope?
4. Can a deleted, superseded or revoked document still be retrieved, cited, downloaded or served from cache?
5. Is retrieved/uploaded/OCR text treated as untrusted data (delimited, no authority over tools/permissions)? Any tool the model can call has an allowlist and typed schema?
6. Are citations created by the app and re-checked for authorisation when resolved?
7. Do error messages avoid revealing the existence of restricted content?
8. Any secret, personal data or full private query in code, tests, logs, fixtures or commit history?
9. Are file inputs validated (signature, size, page limits, archive bombs, macros, encrypted files)?
10. Is there a negative test (cross-tenant, unauthorised, malicious input) for what you just added?

Any "No" without a justified exception blocks the step.
