# ADR-006: Authentication behind an adapter (dev-local first, OIDC/JWT adapter later)
Status: proposed (provider choice follows ADR-007)
Date: 2026-12-10
Context: The platform needs verified identity to derive tenant and role (FR-02). Pilot users are few; customers may later bring their own identity provider. Provider candidates are not yet researched.
Options considered: A. Own minimal email/password + short-lived JWT (dev/pilot only). B. Hosted auth that issues OIDC/JWT (managed Postgres platforms and standalone providers exist). C. Customer SSO per tenant (later).
Decision (interim): implement an `AuthProvider` interface with (1) a **dev-local JWT adapter** for development and tests and (2) a generic **OIDC/JWT verification adapter**. The concrete hosted provider is chosen together with ADR-007 after research; tenant/role always come from our own membership tables, never from client-supplied claims alone.
Evidence: none beyond the references; research pending.
Consequences: Step 1.4 can proceed without picking a vendor; password storage and session security are only implemented if option A is kept (then needs review).
Revisit trigger: choice of hosting provider (ADR-007); first customer SSO request.
