# ADR-008: LLM serving profile (provider-neutral adapter; free hosted APIs for synthetic data only)
Status: proposed (final after the generation benchmark, step 6.8)
Date: 2026-12-10
Context: No GPU; owner prefers free hosted APIs. Verified terms (2026-12-10): Gemini unpaid quota may be used for product improvement with human review and must not receive sensitive/confidential/personal data; Groq free states no training and ≤30-day logs with ZDR available but has small token limits (example: 8,000 tokens/min ⇒ about 2 RAG requests/min by my estimate). The sandbox cannot call these APIs, so real-model runs are done by the owner.
Options considered:
- A. Hosted API, free tier (synthetic/public data only).
- B. Hosted API, paid tier or ZDR (real customer data).
- C. Self-hosted open model on rented/own GPU (vLLM/Ollama) — highest control and cost.
- D. Small local model on the laptop CPU (Ollama) — experiments only.
Decision (interim): `LLMProvider` interface with streaming, timeouts, retries, token accounting, per-tenant provider policy and a **data-class gate** (synthetic/public vs private). Development and the synthetic pilot use A. Any real customer data requires B or C, chosen after re-reading terms (D-025) and after the Dari generation benchmark (6.8). Load tests use a measured stub or paid/local model (A-07).
Evidence: `docs/research/candidates-2026-12.md` §1 #2, #3; D-018, D-025.
Consequences: Provider-specific behaviour (limits, errors, model names) is isolated in adapters; model names are configuration, verified when used.
Revisit trigger: free-tier terms/limits change; Dari quality of free models is insufficient; first real customer.
