# ADR-007: Hosting profile for development and pilot
Status: **accepted by the owner on 2026-12-12** (VM options and prices are still **not verified** — research before any purchase)
Date: 2026-12-10
Context: Owner: Windows 11 laptop (16 GB, no GPU), prefers testing in the cloud on a setup that mirrors production, wants low/zero cost, has used Supabase and Vercel before. Customers may later want their own servers (A-06). Workers (parsing, OCR, embedding) need long-running compute; Supabase provides database/auth/storage, not general long-running Python workers (my reasoning, not yet checked against current Supabase features).
Verified facts (2026-12-10, supabase.com/pricing): Free plan = 500 MB DB, shared CPU/500 MB RAM, 1 GB storage, 50 MB max upload, paused after 1 week of inactivity, 2 active projects, no automatic backups. Pro from $25/month = 8 GB disk, daily backups, no pausing. Vector storage estimate: 1024-dim ≈ 4 KB/vector.
Options considered:
- A. Docker Compose on the laptop for development; a single cloud VM running the **same Compose images** for the pilot (portable to customer servers).
- B. Supabase (managed Postgres) + separate compute host for API/worker + Vercel for the web UI.
- C. Everything on the laptop only (no cloud pilot).
Decision (accepted): **A for development and pilot**; use Supabase Free only for throwaway demos/UI experiments, not as the pilot's system of record (pausing, no backups, 500 MB). Reconsider B if the owner values managed backups/auth more than portability, and only with Pro. Still to research before confirming: VM options/prices and free credits, pgvector support and pooler behaviour on Supabase, Docker Desktop/WSL2 resource use on the laptop (step 1.2).
Evidence: `docs/research/candidates-2026-12.md` §1 #4; requirements NFR-11/12, A-01, A-05, A-06.
Consequences: We maintain Compose files and a deployment guide; a VM needs backups we script ourselves (step 9.6).
Revisit trigger: laptop cannot run the stack (A-01 fails); VM cost/availability problem; a customer demands managed or own-server hosting.
