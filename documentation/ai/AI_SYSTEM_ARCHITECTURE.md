# AI System Architecture

**Status:** Future design only; no provider credentials, models or AI integrations are configured. **Purpose:** Define safe provider-independent AI services for all five pillars.

## Components
- AI gateway: provider adapters, model registry, capability metadata, secrets resolution, rate/cost limits, timeouts and normalized errors.
- Master orchestrator: identity/tenant/module/purpose context, capability selection, approved retrieval, policy check, output validation, approval/execution handoff and audit.
- Specialist agents: bounded domain prompts and tool schemas; each has immutable scope and model-independent contract.
- Retrieval pipeline: licensed/verified ingestion, metadata/ACL, chunking, hybrid search, citations and deletion propagation.
- Policy and approval service: deterministic authorization outside the model; binds exact action payload/hash, limits, approver, expiry and state.
- Evaluation/safety: offline regression and adversarial tests, production sampling under privacy policy, incident suspension and rollback.
- Memory: explicit typed, scoped, source-linked records; user controls and retention/deletion.

## Request lifecycle
Authenticate → resolve active user, tenant, module and purpose → evaluate age/consent and access → determine capability and risk → retrieve allowed context → select provider/model based on capability, policy, budget and availability → send minimized context → parse structured result → validate citations/output/safety → create recommendation or pending action → policy/approval check independent of model → execute only exact permitted action → verify, audit usage/cost and notify. Fail closed for risky actions or missing policy.

## Initial capability scope
Start with text generation, extraction/summarization and structured recommendation; no live tool actions or real-world side effects until each tool has narrow contract, sandbox, approvals and test evidence. No foundation-model fine-tuning required initially; favor prompt engineering, structured content and retrieval-augmented generation.

## Dependencies and risks
Provider terms/regions/retention, licensed sources, identity/tenant policy, output schema, evaluation set, budget, youth safety and incident owner. Prompt injection, hallucinations, data exfiltration, model drift, provider outage and cost spikes are material risks.

## Acceptance criteria
Provider secrets stay backend-only; retrieval honors ACL; model cannot authorize itself; outputs are versioned/evaluated; every action has provenance, policy result, approval and audit; suspension works independently of browser.

## Related documents
[MASTER_AI_ORCHESTRATOR.md](MASTER_AI_ORCHESTRATOR.md), [AI_PROVIDER_GATEWAY.md](AI_PROVIDER_GATEWAY.md), [AI_EVALUATION_AND_SAFETY.md](AI_EVALUATION_AND_SAFETY.md), [AI_SECURITY.md](../security/AI_SECURITY.md).