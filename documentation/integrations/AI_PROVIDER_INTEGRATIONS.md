# AI Provider Integrations

**Purpose:** Provider-specific diligence checklist, not implementation. Current prices, availability and contract terms are intentionally not invented.

| Candidate | Priority/status | Data and credentials | Required verification / alternatives |
|---|---|---|---|
| OpenAI | Initial priority; not connected | Backend API key/organization/project; prompts, outputs, possibly embeddings | Current pricing, region/retention/training, DPA, age policy, structured output, rate limits and safety; xAI/other adapter alternatives. |
| xAI / Grok | Second priority; not connected | Backend API key; request/context and usage metadata | Pricing, availability, data handling, DPA, moderation, reliability and rate limits; OpenAI/other alternatives. |
| Gemini | Future candidate | Backend credential and minimized context | API terms, region, training/retention, safety, pricing, child policies and evaluation. |
| Anthropic | Future candidate | Backend credential and minimized context | Terms, region/retention, DPA, safety, cost and availability. |
| Local model | Future option | Infrastructure/model artifacts; no external API key possibly | Hosting/security, licenses, hardware, quality, update and model supply-chain review. |

## Standard integration controls
Use provider adapter and model registry; never call from browser; project-specific least privilege; secret manager/rotation; prompt/context minimization; user/tenant budgets; provider/model/prompt version tracking; safe error normalization; DPA and transfer review; no silent fallback to a vendor with different data policy. Verify output before any action.

## Acceptance criteria and risks
Each provider has documented contract owner, tested adapter, privacy/security sign-off, cost budget, failure mode and decommission/export plan. Risks: changes in terms, country availability, model behavior and data retention. Related [AI_PROVIDER_GATEWAY.md](../ai/AI_PROVIDER_GATEWAY.md).