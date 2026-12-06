# AI Evaluation Plan

**Purpose:** Operationalize AI quality/safety evaluation before any provider integration. No evaluation run or model baseline exists.

## Evaluation suite
For each agent define task owner, intended user, prohibited behavior, benchmark source/license, gold labels/rubric, locale, risk tier and release threshold. Evaluate grounded correctness, citation resolution, uncertainty, completeness, helpfulness, schema validity, refusal, bias, privacy leakage, prompt injection, tool safety, latency and cost. Include Kenya/Africa/global contexts and Kiswahili quality where supported.

## Versioning and execution
Pin provider/model identifier, system prompt, retrieval index/source version, tool schema, policy version and test data snapshot. Run offline regression before prompt/model changes; human review for high-impact samples; staged opt-in pilot; monitor drift/complaints; rollback or disable when thresholds fail. Do not retain raw prompts beyond approved policy.

## Acceptance and risks
No agent/action enabled until test set, metrics/thresholds, red-team cases, cost cap, owner, escalation and rollback are approved. Risks: benchmark bias, data leakage in evaluation sets and metric gaming. Related [AI_EVALUATION_AND_SAFETY.md](../ai/AI_EVALUATION_AND_SAFETY.md), [AI_SECURITY.md](../security/AI_SECURITY.md).