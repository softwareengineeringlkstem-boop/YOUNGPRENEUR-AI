# Storage and Infrastructure Integration Plan

**Purpose:** Compare future object storage, edge and queue services. No service is provisioned.

## Candidates
Cloudflare R2 or other S3-compatible object storage; Cloudflare DNS/edge/WAF; Redis managed service; PostgreSQL managed service; Render backend/workers; Vercel static frontend. Verify current regions, data transfer/egress, request/storage pricing, encryption, lifecycle/versioning, durability terms, availability, backup/export, IAM, logs, subprocessor/DPA, contractual limits and exit path.

## Design controls
Private buckets by default; tenant-scoped object key and metadata; server-mediated short-lived signed URLs; MIME/type/size validation and malware quarantine; checksums; encryption in transit/at rest; version/lifecycle policy; least-privilege role; access logging. Redis is ephemeral cache/queue support, not sole system of record; durable job state/idempotency remains in database/outbox. Database backups isolated and encrypted.

## Acceptance criteria and risks
Prove restore/export, access isolation, deletion lifecycle, signed URL expiry and disaster recovery before production. Risks: provider lock-in, unexpected egress, regional unavailability, weak bucket policy and inconsistent object/database deletion. Related [DEPLOYMENT_ARCHITECTURE.md](../architecture/DEPLOYMENT_ARCHITECTURE.md), [BACKUP_AND_DISASTER_RECOVERY.md](../deployment/BACKUP_AND_DISASTER_RECOVERY.md).