# Database Architecture Plan

**Purpose:** Conceptual PostgreSQL design; not a migration or production schema. Phase 1 explicitly avoids creating every planned table.

## Principles
PostgreSQL is primary transactional store. Use UUID primary keys for distributed/domain records where appropriate; foreign keys and unique/check constraints enforce invariants; indexes follow observed queries; schema changes via reviewed Alembic/Flask-Migrate migrations. Use `NUMERIC(p,s)`/Decimal for authoritative monetary values, explicit currency code, UTC `TIMESTAMPTZ`, immutable posted accounting events with reversal, and transactions for cross-record invariants. JSONB only for bounded, versioned metadata—not relational facts. pgvector is a future retrieval option, not an authorization layer.

## Logical schemas/domains
Identity/consent/guardianship; organizations/businesses/memberships; academy; incubator; finance; inventory/procurement; sales/CRM; HR/projects; marketing/communications; AI/agents/usage/approvals; automation/boardroom; intelligence/reporting/archive; platform/subscription/integrations/audit/security/support. Entity and retention details in [TABLE_CATALOGUE.md](TABLE_CATALOGUE.md).

## Tenant and access strategy
Tenant-owned rows carry organization/business references and are queried through tenant-scoped repositories. Composite uniqueness and FK constraints prevent ambiguous references. RLS may add defense in depth using transaction-local tenant identity; pool reset and worker context must be proven. RLS is not sole authorization. Search vectors/chunks, caches, exports, analytics and background jobs inherit source ACL and tenant filters.

## Sensitive data
Never store plaintext passwords. Hash using a current, vetted password hashing implementation; MFA recovery secrets and provider credentials require encryption/key management. Prefer external payment tokenization; do not persist card data. Minimize child, employee, customer and health/special-category data. Encrypt backups and file objects; restrict support access and audit.

## Files and integrity
Store large files in private object storage; database holds metadata, owner/tenant, ACL, content type, size, version, checksum, retention, malware status and storage key. Signed URLs short-lived. Deletion propagates to derived text/chunks/embeddings/caches under retention policy.

## Migrations and lifecycle
Review schema diff; test upgrade from prior supported version and backup/restore; use expand/contract for risky changes; define rollback or forward-recovery before deploy. Purge/anonymize based on legal retention schedule; backups expire under documented policy and cannot be treated as undeletable permanent archive.

## Dependencies, risks and acceptance
Need domain owners, query patterns, retention/legal requirements, hosting region, concurrency assumptions and RLS proof. Acceptance: reviewed logical model, referential integrity, isolation tests, migration/restore plan and no floating-point authoritative money. See [ENTITY_RELATIONSHIP_DESIGN.md](ENTITY_RELATIONSHIP_DESIGN.md), [TENANT_ISOLATION.md](TENANT_ISOLATION.md), [DATA_RETENTION.md](DATA_RETENTION.md).