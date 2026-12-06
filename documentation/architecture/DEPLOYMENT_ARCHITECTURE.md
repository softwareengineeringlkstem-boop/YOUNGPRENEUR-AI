# Deployment Architecture

**Purpose:** Propose isolated local, staging and production environments; vendors are proposals pending verification. No environment has been deployed.

## Environments
- **Local:** Vite dev server, Flask dev server, PostgreSQL; optional Redis/Celery when relevant. Local-only synthetic fixtures must be clearly marked and never imported as business records.
- **Staging:** separate frontend/backend/database/cache/storage, test-only credentials and sandbox integrations, representative privacy-safe data, migration/restore testing.
- **Production:** proposed Vercel static frontend; Render Flask API and separate worker process; managed PostgreSQL/Redis; private S3-compatible object storage; Cloudflare DNS/edge; Sentry/OpenTelemetry. Verify availability, regions, contracts, retention, subprocessors, residency and cost before selection.

## Release pipeline
Commit/PR → dependency and secret scans → lint/type/unit/integration tests → build artifact → review/approval → deploy staging → migrations with backup/compatibility check → smoke/security/tenant tests → production approval → gradual rollout → monitor → rollback/recovery plan. Database migrations must use expand/contract where zero-downtime is required; destructive migrations need explicit data backup and approval.

## Configuration and secrets
Per-environment configuration via managed secrets, not repository files. Separate keys and databases by environment. `.env.example` contains placeholders only. Rotate credentials; least privilege; log access and redact values. See [ENVIRONMENT_CONFIGURATION.md](../deployment/ENVIRONMENT_CONFIGURATION.md).

## Operations
TLS/SSL, DNS, trusted proxy settings, CORS allowlist, health/readiness endpoints, rate limits, structured redacted logs, metrics/traces, Sentry alert routing, backup encryption/retention, restore drills, versioning and incident contacts. RPO/RTO, uptime and support targets remain undecided.

## Rollback and disaster recovery
Rollback application independently from DB when schema-compatible; for irreversible migrations use tested forward fix/restore process. Restore into isolated environment, verify checksums and application consistency, document approvals and recovery-point loss. Backups must be protected from production credential compromise.

## Dependencies and risks
Hosting plans, regional availability, legal data-transfer assessment, provider SLAs, worker model, domain ownership and budget. A static frontend/API cross-origin session may need proxy design.

## Acceptance criteria
Production launch only after environment isolation, secrets, TLS, migrations, monitoring, tested backup restoration, incident plan and security/privacy gates are evidenced.

## Related documents
[PRODUCTION_DEPLOYMENT_PLAN.md](../deployment/PRODUCTION_DEPLOYMENT_PLAN.md), [BACKUP_AND_DISASTER_RECOVERY.md](../deployment/BACKUP_AND_DISASTER_RECOVERY.md), [CI_CD_PLAN.md](../deployment/CI_CD_PLAN.md).