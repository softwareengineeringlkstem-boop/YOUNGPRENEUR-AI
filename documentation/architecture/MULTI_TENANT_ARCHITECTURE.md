# Multi-Tenant Architecture

**Purpose:** Plan tenant identity, membership and isolation across organizations, businesses and institutions. **Status:** Design only; no tenant schema or RLS is implemented.

## Tenant hierarchy and membership
A person may join multiple organizations. An organization may own/manage multiple businesses; a business may contain branches, departments, teams, employees and AI agents. Membership records link a user to an organization/business with status, role grants, scope, invitation/expiry and audit history. Ownership records are distinct from operational membership and may have jurisdiction-specific legal significance.

## Request scoping
1. Authenticate principal.
2. Resolve requested tenant from an explicit context/header/path only after validating active membership.
3. Bind tenant context to request/service transaction.
4. Query by tenant-scoped repositories; never trust a client-supplied tenant ID alone.
5. Check resource ACL, role/attributes, purpose and action risk.
6. Emit minimal audit event.

## Isolation controls
- `organization_id`/`business_id` foreign keys on tenant-owned records where appropriate, enforced and indexed.
- Composite unique constraints (tenant + natural key) prevent cross-tenant collisions.
- Repository methods require tenant scope; no generic unscoped access in application paths.
- PostgreSQL RLS may be used as defense in depth with transaction-scoped identity, safe pool reset and migration tests. RLS does not replace service authorization.
- Object-storage keys and signed URLs are tenant scoped, private and short-lived.
- Search, cache, analytics, vector retrieval, jobs, exports and notifications carry tenant/ACL filters; keys include tenant scope.
- Cross-tenant administration is explicit, audited and time-limited.

## Multiple business subscriptions
Subscription ownership and entitlements are separate from individual membership. A user can access several businesses, potentially under different plans; entitlements never broaden data authorization. Billing and operational data have separate permissions.

## Cross-tenant test plan
Create tenants A/B with deliberately similar IDs/data; test read/write/delete/export/search/AI retrieval/cache/report/webhook/file/job paths under A and attempt B access. Include missing tenant context, stale membership, revoked session, background task replay, RLS bypass attempt, connection-pool reuse and admin break-glass tests. All unauthorized paths must deny without leaking whether sensitive records exist.

## Risks and dependencies
Tenant boundary ambiguity, shared search indexes, bulk jobs, support tools and analytics can leak data. Need a canonical tenant model, membership lifecycle, support access policy, RLS operational proof and data processor review.

## Acceptance criteria
Every tenant-owned entity has documented scope; every query/tool/cache/export is tenant-aware; tests prove denial across all surfaces; membership revocation invalidates access promptly.

## Related documents
[DATABASE_ARCHITECTURE.md](../database/DATABASE_ARCHITECTURE.md), [TENANT_ISOLATION.md](../database/TENANT_ISOLATION.md), [SECURITY_TESTING.md](../testing/SECURITY_TESTING.md).