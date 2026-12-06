# AI Security and Abuse Controls

**Purpose:** Protect against model-specific and AI-assisted threats. All controls are planned; no AI features are live.

## Threats
Direct/indirect prompt injection, retrieval poisoning, cross-tenant RAG leakage, malicious file instructions, tool misuse, data exfiltration, insecure output rendering, hallucinated citations, model/provider compromise, excessive agency, unbounded cost and unsafe child interactions.

## Required controls
- Separate system policy from user/retrieved text; mark sources untrusted and delimit them.
- ACL/tenant/age/retention filtering before context enters model; revalidate before citation/output.
- Tool allowlists, typed arguments, narrow capability tokens, egress restrictions and no arbitrary shell/SQL/browser access.
- Model output treated as untrusted; schema, bounds, HTML escaping, business invariants and domain validations.
- Independent authorization engine evaluates principal, tenant, action, resource, amount, level, schedule and policy version.
- Human approval for all L5 actions and prohibited/high-impact actions; approval binds exact immutable payload and expires.
- Reauthorize at execution; revocation/suspension cancels queued work; emergency stop independent of model/provider.
- Provider/API budgets, rate/concurrency limits, timeouts, circuit breakers and anomaly alerts.
- Minimize/redact prompt logging; track provider/model/prompt/retrieval/policy versions; allow incident investigation under controlled access.
- Evals include indirect injection, hidden text/OCR, malicious citations, data exfiltration, tool spoofing, ambiguous approval, cross-tenant context and refusal bypass.

## Risks and acceptance
No prompt-only defense is sufficient. Acceptance: adversarial tests show model cannot reveal inaccessible context, invoke unapproved actions or grant permissions; output rendering is safe; suspension and budget limits function; incident response is defined.

## Related documents
[MASTER_AI_ORCHESTRATOR.md](../ai/MASTER_AI_ORCHESTRATOR.md), [AI_KNOWLEDGE_AND_RAG.md](../ai/AI_KNOWLEDGE_AND_RAG.md), [AI_EVALUATION_PLAN.md](../testing/AI_EVALUATION_PLAN.md).