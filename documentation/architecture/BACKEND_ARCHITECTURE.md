# Backend Architecture

**Purpose:** Define Flask service boundaries and safe patterns for future implementation. **Status:** No backend code exists in this workspace at Phase 1 start.

## Flask application
Use `create_app(config_name)` application factory, configuration classes and extension initialization without side effects at import. Register domain Blueprints beneath `/api/v1/`. Keep request parsing/response formatting in route layer; validate with Pydantic; place authorization and business rules in service/policy layers; use SQLAlchemy repositories and explicit transactions. Use Alembic/Flask-Migrate migrations.

## Domain organization
Identity/auth; organizations/businesses/permissions; academy; incubator; finance; inventory; sales/CRM; procurement; HR; marketing; projects; AI gateway/orchestrator/retrieval/agents/safety; boardroom; autopilot/automation; intelligence/reporting/archive; integrations/billing/notifications/admin/monitoring. Cross-domain operations use service contracts/events rather than circular imports.

## Security pipeline
Request ID and size limits → trusted proxy/host handling → authentication → tenant context resolution → schema validation → server-side policy check → transaction/service → output serialization with field filtering → audit/security event. Never use user-provided tenant IDs without membership validation. Sensitive operations use explicit approval records and idempotency keys.

## Data, jobs and providers
PostgreSQL is authoritative for structured records. Large files stay in private object storage. Long jobs use Celery/Redis only after worker deployment and retry/idempotency design. AI and payments are adapter interfaces; secrets resolved server-side from environment/managed secret service. Outbound calls need timeouts, allowlisted destinations, bounded retries and cost/rate controls.

## Errors and observability
Consistent problem/error envelope; no stack traces/secrets to clients. Structured logs redact personal/financial content. Metrics/traces capture latency, outcomes, provider cost and job health with minimized attributes. Audit events are separate from diagnostic logs.

## Dependencies and risks
Session model, hosting process model, DB pool limits, migration rollback, tenant query discipline, async task delivery and policy service ownership are open. SQL injection, mass assignment, authorization gaps, SSRF, unsafe deserialization and provider failures are key threats.

## Acceptance criteria
App factory allows isolated test configuration; each Blueprint has explicit schemas and authorization; migrations and tenant tests exist; async work is idempotent; credentials never appear in response/logs.

## Related documents
[API_ARCHITECTURE.md](../api/API_ARCHITECTURE.md), [DATABASE_ARCHITECTURE.md](../database/DATABASE_ARCHITECTURE.md), [SECURITY_ARCHITECTURE.md](../security/SECURITY_ARCHITECTURE.md).