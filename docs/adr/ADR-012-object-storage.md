# ADR-012: Object storage behind an interface; filesystem default, S3-compatible optional
Status: accepted (2026-12-12)
Date: 2026-12-12
Context: Originals, page images and exports must be stored immutably per tenant. The reference plan chose MinIO locally. Research on 2026-12-12: MinIO Community Edition is in maintenance mode, has published no official images or binaries since October 2025, and its repository was archived in April 2026 (AGPLv3). Alternatives: SeaweedFS (Apache-2.0, Go, single node possible), RustFS (Apache-2.0, still alpha/RC per sources), Garage (AGPLv3, designed for 3+ nodes), Ceph RGW (heavy).
Options considered:
- A. Keep MinIO built from source — supply-chain and patching burden for a solo developer.
- B. Self-hosted S3 service (SeaweedFS first candidate) always in the stack.
- C. `ObjectStore` interface: filesystem backend by default (docker volume / VM disk), S3-compatible backend (cloud S3 or SeaweedFS) when needed.
Decision: C. V1 pilot on one VM uses the filesystem backend with per-tenant directories and SHA-256 hashing. **Update 2026-12-21 (D-038):** the S3 backend is *not* built in step 1.8; it is added when first needed and must pass the same contract tests (`tests/unit/test_object_store.py`).
Evidence: `docs/research/candidates-2026-12.md` §5; D-028.
Consequences: Fewer moving parts in dev; backups must include the object directory (step 9.6); horizontal scaling of workers needs shared storage (then S3 backend).
Revisit trigger: more than one app host needs the files; customer requires S3; filesystem backup/restore proves error-prone.

## Implementation notes (step 1.8)
`rag.storage` (`ObjectStore` protocol, `FilesystemObjectStore`, `revision_key`): keys are server-generated ASCII ids; tenant directory per tenant id; atomic write (temp file + fsync + rename); same key + same content is a no-op, different content raises `ObjectExists` (originals are immutable); hash verification on read; size limit enforced while streaming; symlink and `..` escapes refused; Windows reserved names refused. 41 contract tests.
