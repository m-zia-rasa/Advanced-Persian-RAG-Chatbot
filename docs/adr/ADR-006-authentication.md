# ADR-006: Authentication behind an adapter (dev-local first, OIDC/JWT adapter later)
Status: accepted as interface + two adapters (step 1.4); hosted provider still to be chosen
Date: 2026-12-10
Context: The platform needs verified identity to derive tenant and role (FR-02). Pilot users are few; customers may later bring their own identity provider. Provider candidates are not yet researched.
Options considered: A. Own minimal email/password + short-lived JWT (dev/pilot only). B. Hosted auth that issues OIDC/JWT (managed Postgres platforms and standalone providers exist). C. Customer SSO per tenant (later).
Decision (interim): implement an `AuthProvider` interface with (1) a **dev-local JWT adapter** for development and tests and (2) a generic **OIDC/JWT verification adapter**. The concrete hosted provider is chosen together with ADR-007 after research; tenant/role always come from our own membership tables, never from client-supplied claims alone.
Evidence: none beyond the references; research pending.
Consequences: Step 1.4 can proceed without picking a vendor; password storage and session security are only implemented if option A is kept (then needs review).
Revisit trigger: choice of hosting provider (ADR-007); first customer SSO request.

## Implementation notes (step 1.4, 2026-12-14)
`rag.tenancy.tokens` (`DevLocalJwtVerifier`, `OidcJwtVerifier`, `StaticJwks`, `HttpJwks`), `rag.tenancy.identity` (`authenticate`, `resolve_tenant_context`), `rag.api.deps`. 144 unit and 70+24 integration tests cover bad tokens (expired, wrong key/issuer/audience, `alg: none`, algorithm confusion, missing claims), forged `X-Tenant` headers, query/body tenant forgery and role checks. Decision D-034. Not yet proven: a real identity provider and the live JWKS fetch.
