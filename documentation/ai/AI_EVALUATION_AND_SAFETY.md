# AI Evaluation and Safety Plan

**Purpose:** Govern pre-release and ongoing evaluation; no models/prompts are currently deployed.

## Evaluation dimensions
Task quality, factuality, source faithfulness, citation resolution, uncertainty calibration, structured-output validity, multilingual English/Kiswahili quality, age-appropriateness, bias/fairness, privacy leakage, refusal, prompt-injection resistance, tool safety, latency and cost. High-impact domains (finance, HR, legal/compliance, child use) need stricter independent review.

## Test assets and workflow
Versioned representative synthetic/authorized test corpus; no production personal data by default. Include positive, negative, adversarial, out-of-scope, stale-source, missing-context, cross-tenant and multilingual cases. Record provider/model/prompt/retriever/tool/policy versions. Establish baseline and release threshold before rollout; human experts review gold labels and disagreement.

## Safety controls
Output schema validation; bounded input/output; content/safeguarding policy; source citations; prompt injection separation; tool allowlists; external policy engine; approval gates; emergency disable; cost/rate limits; logging minimization; incident handling. Safety layers are defense in depth, not a guarantee.

## Rollout and monitoring
Offline evaluation → internal sandbox → limited opt-in pilot → monitored rollout with rollback criteria. Track aggregate quality, refusals, errors, provider drift, abuse, cost and incidents while minimizing personal data. User reports flow to triage, correction, suspension and re-evaluation.

## Acceptance criteria and risks
No production agent/action until its task-specific eval suite, abuse cases, owner, thresholds, monitoring and rollback are approved. Risks: benchmark leakage, overfitting, data drift and misleading single-score summaries. Related [AI_SECURITY.md](../security/AI_SECURITY.md), [AI_EVALUATION_PLAN.md](../testing/AI_EVALUATION_PLAN.md).