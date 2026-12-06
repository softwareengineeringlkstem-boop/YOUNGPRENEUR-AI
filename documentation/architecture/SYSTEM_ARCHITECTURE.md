# System Architecture

**Status:** Proposed target architecture; Phase 1 contains no running services. **Purpose:** Define boundaries and core flows for future delivery.

## Logical architecture
1. **Browser presentation:** Vite builds static HTML5 pages containing their structure, inline style and page JavaScript; vanilla JS calls APIs. Shared modules/assets are allowed. No frontend secret storage.
2. **API edge:** HTTPS, request limits, security headers, origin/CSRF policy appropriate to the selected session model, rate limiting, request IDs.
3. **Flask application:** application factory, configuration profiles, registered Blueprints, Pydantic boundary schemas, service layer, authorization policies and SQLAlchemy repositories.
4. **PostgreSQL:** primary system of record with UUID keys, relational constraints, migrations, indexes, exact decimals for money, UTC timestamps, JSONB only when justified, pgvector only after retrieval controls are validated. Row-level security evaluated as defense in depth.
5. **Async processing:** future Celery workers and Redis for scheduled/long-running jobs, idempotency, bounded retries, dead-letter handling and monitoring.
6. **AI gateway:** central backend provider adapters, model registry, routing, usage/cost limits, orchestrator, authorized retrieval, tool allowlists, independent approval engine and evaluations.
7. **Object storage:** large documents/media with private buckets, encryption, malware scanning, checksums and signed short-lived access; metadata/ACLs in PostgreSQL.
8. **External adapters:** payment, messaging, AI, research, analytics and identity integrations isolated behind interfaces and explicit consent/scope.
9. **Operations:** structured redacted logs, metrics/traces, alerting, backups, restore drills, release/migration controls and incident response.

## Request and action flow
Browser request → authentication → resolve explicit active organization/business → validate payload → authorize user/resource/action → service operation → tenant-scoped database transaction → response/audit. For AI: request → policy/context resolution → ACL-filtered retrieval → provider adapter → output schema/safety checks → (proposed tool action) independent policy/approval decision → executor → verify outcome → audit/notify. The model never decides its own access.

## Deployment environments
Local development, staging and production are isolated in accounts, databases, secrets and integration credentials. Proposed initial hosting: Vercel for static frontend, Render for Flask/workers, managed PostgreSQL/Redis and S3-compatible storage, subject to availability, data-residency, security, cost and legal due diligence. See [DEPLOYMENT_ARCHITECTURE.md](DEPLOYMENT_ARCHITECTURE.md).

## Architectural qualities
Modularity by domain; versioned APIs; idempotent external operations; clear data ownership; tenant isolation; portability; provider independence; accessibility; observability; least privilege; migration and backup discipline.

## Dependencies and risks
Identity/session choice, hosting region/data transfer, connection pooling, worker operation, provider reliability, object retention, licensed sources and cost envelope are undecided. Largest risks: cross-tenant leakage, broad scope, model/tool misuse, provider lock-in and backup compromise.

## Acceptance criteria
- Trust boundaries, sensitive flows and tenant context are explicit.
- AI, payments, file handling and automation cannot bypass authorization.
- Each deployable component has owner, monitoring, recovery and secret policy before production.

## Related documents
[TECHNOLOGY_STACK.md](TECHNOLOGY_STACK.md), [BACKEND_ARCHITECTURE.md](BACKEND_ARCHITECTURE.md), [MULTI_TENANT_ARCHITECTURE.md](MULTI_TENANT_ARCHITECTURE.md), [THREAT_MODEL.md](../security/THREAT_MODEL.md).