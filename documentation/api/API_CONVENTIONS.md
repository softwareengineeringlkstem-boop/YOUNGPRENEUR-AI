# API Conventions

**Purpose:** Normative planned REST conventions under `/api/v1/`. Status: specification only.

## Naming and methods
Use lowercase plural resource nouns, nested paths only when ownership is meaningful, explicit action endpoints for transitions, consistent status codes. Avoid verbs in ordinary CRUD routes. Do not expose ORM internals or provider SDK structures.

## Payloads and validation
JSON with documented field types/limits; reject unknown sensitive fields; normalize only where semantics are clear. Pydantic validates structure; services validate business invariants and authorization. Dates in UTC ISO 8601; monetary amounts use exact decimal representation plus currency; IDs are opaque UUIDs where appropriate.

## Authentication and authorization
Secure session/cookie or token design is an open Phase 2 decision. Require server-side identity, active tenant membership and resource/action policy for every private route. CSRF/CORS strategy depends on session design. No API key in browser code.

## Pagination/filter/sort
Cursor pagination preferred for changing datasets; enforce maximum page size. Filters and sorting use explicit allowlists and indexes; tenant scope is implicit server-side and cannot be removed by query parameter. Response includes data and pagination cursor/has_more metadata.

## Idempotency and concurrency
Use idempotency keys for payments, external side effects and retryable creation; persist status and payload fingerprint; reject key reuse with different payload. Use optimistic version/ETag where concurrent edits matter.

## Acceptance and related docs
OpenAPI contract, validation tests, tenant tests, rate limits and examples are required before release. See [ERROR_HANDLING.md](ERROR_HANDLING.md), [WEBHOOK_ARCHITECTURE.md](WEBHOOK_ARCHITECTURE.md), [API_ARCHITECTURE.md](API_ARCHITECTURE.md).