# Database Tenant Isolation Plan

**Purpose:** Define tenant-safe database access and verification; no database or RLS policy is currently implemented.

## Scope
Applies to organizations, businesses, institutions, branches, records, files, vectors, caches, exports, background jobs, analytics, webhooks and support tools. See [MULTI_TENANT_ARCHITECTURE.md](../architecture/MULTI_TENANT_ARCHITECTURE.md).

## Planned controls
- Canonical tenant identity and membership tables; membership status/role checked on each request.
- Tenant foreign key on tenant-owned records, composite unique constraints, scoped indexes, restrictive foreign keys.
- Tenant-required repository/service APIs; avoid unscoped query helpers.
- Resolve transaction-scoped tenant context; if PostgreSQL RLS is adopted, use `SET LOCAL` within transaction, reset safely on pooled connections, and prevent app role from bypassing policy.
- Worker messages carry tenant, actor, purpose, source, permission snapshot/version and idempotency key; revalidate before execution.
- Search/vector results are filtered before/at retrieval and again before serialization; embeddings never broaden source ACL.
- Cache keys, object paths, exports and webhook mappings include tenant identifiers and are authorization checked.
- Support access requires purpose, ticket, approval, expiry and immutable audit.

## Verification matrix
Test tenant A access to own record succeeds; B's record is denied for read/write/list/count/search/vector/export/file/job/report paths. Test revoked membership, missing context, forged IDs, pooled connection reuse, worker replay, admin support session, migration bypass, bulk import and error messages. Assertions check no existence oracle or cached leakage.

## Risks / dependencies
RLS can be misconfigured, connection context can leak, shared index filtering can fail, and global admin queries can escape scope. Choose RLS strategy only after architecture test and database role review.

## Acceptance criteria
Automated negative tests cover every data surface; database and service tests both enforce expected isolation; access denials are monitored without exposing private record details. Related [SECURITY_TESTING.md](../testing/SECURITY_TESTING.md), [THREAT_MODEL.md](../security/THREAT_MODEL.md).