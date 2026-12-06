# AI Provider Gateway and Integration Plan

**Purpose:** Keep modules independent of vendor APIs and protect credentials. No provider is connected in Phase 1. Initial priority: OpenAI, then xAI/Grok; Gemini, Anthropic and local models are future adapters.

## Adapter contract
Normalized `generate`, `embed` (later), and optional structured-output capability; inputs include model ID, system/prompt versions, policy-approved messages/context, token/latency/cost budgets and request ID. Output includes normalized content/structured result, provider/model, usage, finish/error status, safety metadata and provider request reference. Do not normalize away material provider limitations.

## Registry and routing
Registry records provider/model ID, capabilities, context window, supported modalities/structured outputs, region/data handling, cost source/date, availability state and evaluation score. Routing selects only allowlisted models fitting task, privacy/age policy, quality, latency, context, cost and region. No silent provider fallback that changes data policy; fallback must pass equivalent policy checks and be disclosed/audited.

## Security and operations
Secrets from server-side secret management; separate environment credentials; least privilege; rotation; never log key or raw sensitive prompt by default. Per-user/tenant/provider rate and spend limits, concurrency controls, timeouts, retry only safe transient errors, circuit breaker, deduplication where applicable, usage attribution and budget stop. Provider terms, training/data retention, regional processing, subprocessor/DPA, safety settings and deletion capabilities verified before approval.

## Prompt and output governance
Prompts have immutable version IDs, owner, test set and changelog. Structured outputs use strict schema validation and bounded sizes. Refusal, truncation, timeout and malformed outputs are distinct states. Model output is untrusted data; no direct SQL, shell, URL fetch or arbitrary tool call.

## Initial provider due diligence
OpenAI and xAI/Grok are priorities, not verified endorsements or availability claims. For each, validate current API terms, price, geographic availability, data residency/retention, DPA, age policy, rate limits, structured output, moderation, reliability and supported billing. Gemini/Anthropic/local support stays future until independently reviewed.

## Dependencies, risks and acceptance
Requires budget ceilings, privacy assessment, model evaluation and secret manager. Acceptance: contract tests per adapter; recorded provider/model/version; no unauthorized fallback; limits block usage predictably; provider outage does not bypass safeguards.

## Related documents
[INTEGRATION_CATALOGUE.md](../integrations/INTEGRATION_CATALOGUE.md), [AI_USAGE_AND_COST_CONTROL.md](../costing/AI_USAGE_AND_COST_CONTROL.md), [ENVIRONMENT_CONFIGURATION.md](../deployment/ENVIRONMENT_CONFIGURATION.md).