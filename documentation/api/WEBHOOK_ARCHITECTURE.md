# Webhook Architecture

**Purpose:** Plan inbound/outbound event delivery for payment and other integrations. No webhook endpoint is implemented.

## Inbound processing
Receive only HTTPS requests at provider-specific endpoint → enforce body/size limits → verify signature over exact raw body with environment-specific secret → validate timestamp/replay window → deduplicate provider event ID with unique constraint → persist minimal event in inbox → acknowledge promptly → process asynchronously and idempotently → reconcile against provider API where safe → record outcome/audit. Never trust client-provided payment status.

## Outbound delivery
Create event from committed transaction/outbox; sign payload with rotating secret; include event ID/version/time; retry bounded with backoff; receiver can deduplicate. Do not include unnecessary sensitive fields. Provide delivery status, redacted logs and replay controls limited to authorized operators.

## Security and operations
Secret rotation with overlap; IP allowlists only as supplemental; no unauthenticated replay; dead-letter and reconciliation queue; queue size/rate monitoring; strict egress/SSRF controls. Idempotency keys bind event and operation. Duplicate event must not double-count payment/refund/order.

## Dependencies, risks and acceptance
Provider signature semantics and retry behavior vary and must be verified. Acceptance: valid signature succeeds; altered/replayed/expired payload rejected; duplicate event produces one business effect; transient processing failure recovers safely; audit and reconciliation available.

## Related documents
[PAYMENT_INTEGRATIONS.md](../integrations/PAYMENT_INTEGRATIONS.md), [END_TO_END_SCENARIOS.md](../testing/END_TO_END_SCENARIOS.md), [API_CONVENTIONS.md](API_CONVENTIONS.md).