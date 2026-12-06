# API Error Handling

**Purpose:** Define consistent, safe API failure behavior. No API implementation exists.

## Error envelope
Return stable machine code, human-safe message, request/trace ID, optional field-level validation details and retryability indicator. Do not disclose stack traces, SQL, secret values, internal provider prompt, existence of protected records or cross-tenant IDs. Error language may localize; machine code remains stable.

## Planned categories
400 malformed/invalid payload; 401 missing/expired authentication; 403 denied (or carefully selected non-enumerating 404); 404 absent accessible resource; 409 conflict/idempotency/version; 422 domain validation; 429 rate/quota; 5xx service/provider failure with generic details. Exact mapping defined per endpoint. Use `Retry-After` where appropriate.

## External provider failures
Normalize timeout, unavailable, rejected, quota, malformed response and uncertain side-effect states. Retry only safe idempotent transient calls with bounded backoff. For ambiguous payment/action outcome, reconcile provider state before retry. Surface partial completion with operation ID and recovery guidance, never imply success on timeout.

## Dependencies, risks and acceptance
Needs API contract, privacy-safe localization and monitoring. Acceptance: clients receive actionable safe errors, operators can correlate request IDs, no secrets/PII leak, retries do not duplicate side effects. Related [API_ARCHITECTURE.md](API_ARCHITECTURE.md), [WEBHOOK_ARCHITECTURE.md](WEBHOOK_ARCHITECTURE.md).