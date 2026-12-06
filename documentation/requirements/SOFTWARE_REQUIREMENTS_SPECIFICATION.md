# Software Requirements Specification (SRS)

**Purpose:** State externally observable system requirements and constraints for future engineering and verification. **Status:** Planned system specification; no software behavior is implemented here.

## 1. System context
Browser-based frontend served/built with Vite communicates with a versioned Flask REST API. Flask application factory and Blueprints separate domains; SQLAlchemy maps PostgreSQL; Alembic/Flask-Migrate manages schema; Pydantic validates boundary payloads. Future workers use Celery/Redis for durable asynchronous tasks. AI providers are accessed only through a backend gateway. Object storage holds large files. See [SYSTEM_ARCHITECTURE.md](../architecture/SYSTEM_ARCHITECTURE.md).

## 2. Interfaces
- User interface: responsive semantic HTML; pages keep their structure/style/module script together, shared utilities may be separate.
- API: JSON over HTTPS, `/api/v1/`, documented OpenAPI, consistent errors and pagination.
- Data: PostgreSQL with UUID identifiers, foreign keys, exact decimal money, UTC timestamps, indexes and tenant context; JSONB only for justified flexible metadata.
- External services: adapters with scoped credentials, timeouts, retries, webhook authentication, idempotency and documented failure behavior.

## 3. Functional requirements
Requirements in [FUNCTIONAL_REQUIREMENTS.md](FUNCTIONAL_REQUIREMENTS.md) are normative when prioritized for a release. Every write and sensitive read must be authenticated, authorized, validated and auditable. AI suggestions are not actions; a separate policy/approval service makes authorization decisions.

## 4. Data and business rules
- A person may belong to multiple organizations/businesses; active tenant is explicit.
- Records inherit tenant scope unless explicitly global/public and reviewed.
- Membership role alone may be insufficient: attributes, record sensitivity, purpose, age state and jurisdiction can further restrict.
- Financial records use exact numeric storage; posted ledger entries balance and are amended by controlled reversal.
- AI output must mark sourced evidence, assumptions, estimates and uncertainty.
- Deletion/retention is policy-driven and cannot be bypassed by backups or the Legacy Vault.
- Dates/times are stored in UTC; display uses configured timezone.

## 5. User classes
See [USER_ROLES_AND_USE_CASES.md](USER_ROLES_AND_USE_CASES.md). Roles are permission bundles, not proof of identity or professional qualification. AI executive/assistant accounts are non-human principals with constrained scopes.

## 6. Non-functional requirements
Security, privacy, availability, accessibility, performance, reliability, portability, observability, localization and maintainability are defined in [NON_FUNCTIONAL_REQUIREMENTS.md](NON_FUNCTIONAL_REQUIREMENTS.md). Numeric SLOs remain open until load assumptions and hosting are selected.

## 7. Security and privacy requirements
Backend authorization, deny-by-default tenant queries, protection against OWASP web/API risks, secure secret storage, encrypted transport/storage, MFA options, audit records, data rights, child safeguarding, AI retrieval controls and incident response are release gates. Legal applicability requires qualified Kenya review.

## 8. Verification and acceptance
Unit, integration, API, tenant-isolation, authorization, end-to-end, AI, accessibility, performance, recovery and UAT evidence is required; see [TESTING_STRATEGY.md](../testing/TESTING_STRATEGY.md). No test is claimed executed in Phase 1 because this workspace contained no existing project/tests.

## 9. Dependencies, risks and open decisions
Requires approved identity, tenant and consent model, retention schedule, jurisdiction configuration, provider diligence, source licensing and deployment budget. Open choices include session/token design, MFA provider, age assurance mechanism, hosting/data residency, billing model, accounting policy, source search provider and service SLOs.

## 10. Acceptance criteria
- Each requirement is uniquely identified and testable.
- API/database/security/privacy documents agree on tenant context and enforcement.
- Any unresolved or unverifiable item is explicitly marked rather than assumed complete.

## Related documents
[API_ARCHITECTURE.md](../api/API_ARCHITECTURE.md), [DATABASE_ARCHITECTURE.md](../database/DATABASE_ARCHITECTURE.md), [SECURITY_ARCHITECTURE.md](../security/SECURITY_ARCHITECTURE.md), [PRIVACY_AND_DATA_GOVERNANCE.md](../privacy/PRIVACY_AND_DATA_GOVERNANCE.md).