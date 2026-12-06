# AI Usage and Cost Control

**Purpose:** Plan budget and abuse controls for future AI usage. No current prices or usage are asserted.

## Cost model inputs
Requests by tenant/user/agent; provider/model; input/output tokens or modality minutes; embedding volume; retries; evaluation traffic; storage; geography/tax; currency/FX; support. Capture provider usage where available and clearly label estimates where not.

## Controls
Per-user/tenant/provider quotas; daily/monthly caps; request and output-size bounds; rate/concurrency limits; tool execution budgets; approval for cap changes; alert thresholds; hard stop; admin kill switch; anomaly detection; retry ceilings; cache only non-sensitive, authorized outputs with expiry; route only to models meeting quality/privacy policy. Do not silently downgrade safety controls to save cost.

## Reporting and governance
Attribute spend to purpose/module/model/version; aggregate without leaking prompts; review cost per validated task/outcome; reconcile provider invoices; monitor unexpected usage and provider price changes. Maintain emergency disable and fallback behavior that does not alter privacy terms without consent.

## Acceptance criteria and risks
Simulate budget exhaustion, abuse, provider price change, retry storm and fallback. Exceeding hard cap blocks new requests/actions with clear message. Risks: inaccurate token cost estimates, currency changes and model/provider usage reporting gaps. Related [AI_PROVIDER_GATEWAY.md](../ai/AI_PROVIDER_GATEWAY.md), [INFRASTRUCTURE_COST_PLAN.md](INFRASTRUCTURE_COST_PLAN.md).