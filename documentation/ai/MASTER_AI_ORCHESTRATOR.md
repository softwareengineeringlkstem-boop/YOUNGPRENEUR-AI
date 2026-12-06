# Master AI Orchestrator Specification

**Purpose:** Define the central, policy-constrained AI request lifecycle. Planned architecture; no orchestrator implementation exists.

## Responsibilities
1. Receive request and assign trace/request ID.
2. Identify authenticated user/service principal and age/consent state.
3. Resolve organization/business, membership and active module.
4. Determine request purpose, risk class and needed capability.
5. Retrieve only authorized records, licensed knowledge and approved memory.
6. Select allowlisted specialist agent, provider and model using policy/capability/cost/availability.
7. Select least-privilege tools from explicit allowlist; validate schemas and scopes.
8. Apply deterministic permission, spending, schedule and approval policies outside model.
9. Invoke adapter with minimized context and budget/time limits.
10. Validate structured output, citations, policy compliance and uncertainty.
11. Return response or create a pending, immutable action proposal for human approval.
12. Execute only if policy says allowed and all required approvals remain valid; verify result.
13. Record safe audit/usage metadata, cost and outcome; notify/escalate.
14. Monitor performance, drift, misuse and cost; support emergency suspension.

## Trust boundaries
The LLM is untrusted and may be influenced by user content, documents or provider output. Tool executor, authorization service, retrieval ACL filter, secret store and ledger/payment services are separate trust boundaries. Prompt wording cannot override code-level policy.

## Request envelope
Principal ID/type; tenant IDs; module/purpose; request/correlation ID; locale/timezone; eligibility/consent flags; risk level; requested capability; authorized record references; agent profile and permission ceiling; provider/model budget; deadline; policy version. Do not include unnecessary sensitive data.

## Failure policy
Missing identity/tenant/policy/ACL/citation, malformed output, unknown tool, exceeded budget, provider timeout or uncertain side effect => deny or return a non-actionable explanation; risky operations enter human review. Retry only safe idempotent requests. Record failure class without sensitive prompt leakage.

## Dependencies and risks
Depends on stable role/attribute model, retrieval controls, action schema, model registry, audit design and operations. Risks: confused deputy, stale authorization, context injection, replay, secret leakage and open-ended spending.

## Acceptance criteria
All 14 responsibilities can be traced to tests; actions are re-authorized at execution; revocation invalidates pending/queued work; no model output can directly invoke privileged service; audits identify model/prompt/policy/action version.

## Related documents
[AI_SYSTEM_ARCHITECTURE.md](AI_SYSTEM_ARCHITECTURE.md), [AI_EXECUTIVE_SPECIFICATION.md](AI_EXECUTIVE_SPECIFICATION.md), [AI_AUTOPILOT_SPECIFICATION.md](AI_AUTOPILOT_SPECIFICATION.md).