# Security Architecture

**Purpose:** Establish defense-in-depth requirements for future services. No controls are asserted as implemented by Phase 1.

## Security objectives and trust boundaries
Protect account, tenant/business, child, financial, HR, customer, AI and archive data; preserve integrity, availability and accountability. Boundaries: browser/API, API/database, tenant/tenant, app/storage, workers/queue, orchestrator/model, provider, administrators/support and backup/production.

## Planned controls
- Authentication with secure password hashing, session expiry/revocation, MFA options, recovery and abuse detection.
- RBAC+ABAC enforced server-side; deny by default; least privilege; separation of duties; step-up auth for sensitive changes.
- Tenant-aware repositories and optional PostgreSQL RLS defense in depth; cross-tenant testing.
- TLS, encryption at rest/backups/object storage, managed key/secret vault, rotation and access logs.
- Pydantic validation, parameterized ORM queries, output encoding, CSP/security headers, CSRF strategy, SSRF allowlists, upload size/type scanning and safe storage.
- Rate limits, quotas, abuse monitoring, anti-enumeration, webhook signatures/replay protection and idempotency.
- Immutable/append-oriented audit for access, permission, finance, AI, integration and admin actions; redact sensitive content.
- Dependency/container/secret scanning, patch cadence, secure build/deploy, code review and threat modeling.
- Monitoring, incident response, encrypted backups, restore drills, least-privilege break-glass and vendor review.

## AI and automation controls
Tool allowlists and typed schemas; ACL-filtered retrieval; prompt-injection defense; output validation; independent permission/approval engine; finite budgets; emergency agent suspension; revalidation at execution; audit source/action/approver/result. See [AI_SECURITY.md](AI_SECURITY.md).

## Dependencies and risks
Need data classification, threat model owners, identity/session choice, hosting responsibility matrix, key management, vulnerability response SLAs and incident contacts. Risks: cross-tenant leakage, stolen credentials, malicious uploads, insider abuse, provider compromise and backup compromise.

## Acceptance criteria
Security controls have owners and tests; critical threats have mitigations and residual risk acceptance; production blocks on unresolved critical/high findings and untested recovery paths.

## Related documents
[THREAT_MODEL.md](THREAT_MODEL.md), [INCIDENT_RESPONSE_PLAN.md](INCIDENT_RESPONSE_PLAN.md), [SECURITY_TESTING.md](../testing/SECURITY_TESTING.md).