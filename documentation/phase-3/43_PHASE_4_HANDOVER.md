# 43 Phase 4 Handover

Phase 4 — Organizations, Businesses and Permissions — may reuse `User.id`, server sessions, platform roles, profile, consent and audit foundations.

## Required Phase 4 scope
- Organizations and memberships.
- Businesses and ownership records.
- Branches/departments.
- Team memberships/invitations.
- Organization/business role assignments.
- Business context switching.
- Tenant-scoped authorization and RLS design.
- Organization and business audit logs.

## Constraints
A user is not automatically a business owner. Platform roles are distinct from business roles. Organization/business context must be checked independently from the authenticated identity. Cross-tenant access remains denied by default.

## Dependencies
PostgreSQL migration execution, tenant model decision, identity stability and qualified privacy/role review.