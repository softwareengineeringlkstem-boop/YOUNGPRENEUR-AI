# API Architecture

**Purpose:** Define versioned REST API conventions and service boundaries. No API is implemented or exposed in Phase 1.

## Base and domain groups
`/api/v1/` with groups for authentication; users; organizations; businesses; Academy; Incubator; finance; inventory; sales; CRM; procurement; HR; marketing; projects; AI; executives; Boardroom; approvals; Autopilot; automation; intelligence; reports; archive; integrations; billing; notifications; community; administration.

## Request lifecycle
HTTPS → request ID/limits → auth → active tenant resolution → Pydantic validation → authorization policy → service/domain transaction → ORM persistence → response serialization/field filtering → audit/metrics. Sensitive writes require idempotency key and/or approval. AI provider calls are backend-only.

## Conventions
Resource nouns and plural collection paths; GET read, POST create/action where semantically justified, PUT full replace, PATCH partial update, DELETE only when lifecycle/legal policy permits. JSON request/response, stable IDs, UTC ISO-8601 timestamps, explicit currency code, Decimal serialized as decimal string/number contract without precision loss. Cursor pagination at scale; bounded page size; allowlisted filters/sorts; explicit API version and deprecation window.

## Documentation and compatibility
Generate/maintain OpenAPI from route/schema contracts; document auth scopes, tenant context, errors, rate limits, idempotency, examples without secrets and webhook signature behavior. Contract tests prevent undocumented breaking changes.

## Dependencies and risks
Session model, API origin/CORS, public vs private route policy, pagination volume and version lifecycle are open. Risks: mass assignment, IDOR, data overexposure, inconsistent errors and tenant context omission.

## Acceptance criteria
Every endpoint has owner, schema, auth/authorization, tenant scope, rate limit, error contract and tests; OpenAPI matches runtime; no endpoint trusts frontend permissions.

## Related documents
[API_CONVENTIONS.md](API_CONVENTIONS.md), [API_ENDPOINT_CATALOGUE.md](API_ENDPOINT_CATALOGUE.md), [ERROR_HANDLING.md](ERROR_HANDLING.md), [WEBHOOK_ARCHITECTURE.md](WEBHOOK_ARCHITECTURE.md).