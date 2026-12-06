# API Endpoint Catalogue (Planned)

**Purpose:** Outline versioned endpoint families; individual paths are not final contracts and none are implemented. Base `/api/v1/`; private operations require auth, active tenant and backend policy.

| Group | Planned resource examples | Key controls |
|---|---|---|
| Authentication | `/auth/register`, `/auth/sessions`, `/auth/recovery`, `/auth/mfa` | Rate limit, anti-enumeration, CSRF/session security. |
| Users | `/users/me`, `/users/{id}`, `/profiles` | Self/administrator scope, field filtering. |
| Organizations | `/organizations`, `/memberships`, `/invitations`, `/roles` | Tenant admin authority, auditable grants. |
| Businesses | `/businesses`, `/branches`, `/settings`, `/goals` | Explicit membership and locale/jurisdiction config. |
| Academy | `/courses`, `/lessons`, `/enrollments`, `/attempts`, `/certificates` | Learner/institution ACL, child protections. |
| Incubator | `/ideas`, `/research`, `/experiments`, `/plans`, `/projections` | Source provenance, privacy and assumption labels. |
| Finance | `/accounts`, `/journal-entries`, `/transactions`, `/invoices`, `/approvals` | Exact decimals, balanced ledger, separation of duties. |
| Inventory | `/products`, `/warehouses`, `/stock-movements`, `/reorders` | Tenant scope and movement integrity. |
| Sales / CRM | `/orders`, `/sales`, `/customers`, `/leads`, `/tickets` | Consent, idempotency, record ACL. |
| Procurement | `/suppliers`, `/requisitions`, `/purchase-orders`, `/receipts` | Limits, approvals, matching and audit. |
| HR | `/employees`, `/leave`, `/attendance`, `/reviews` | Highly restricted fields and purpose limitation. |
| Marketing | `/campaigns`, `/posts`, `/publications`, `/analytics` | Consent, provider scopes, spend approvals. |
| Projects | `/projects`, `/tasks`, `/dependencies`, `/comments` | Membership, attachment scan and cycle validation. |
| AI | `/ai/sessions`, `/ai/requests`, `/ai/usage` | Gateway only, budgets, ACL, no secret exposure. |
| Executives / Boardroom | `/executives`, `/meetings`, `/minutes`, `/decisions` | Human activation, explicit scope and audit. |
| Approvals | `/approvals`, `/approvals/{id}/decision` | Exact action binding, expiry, separation of duties. |
| Autopilot / Automation | `/autopilot/config`, `/workflows`, `/executions`, `/pause` | Independent policy, idempotency, kill switch. |
| Intelligence / Reports | `/kpis`, `/reports`, `/forecasts` | Source, metric definition, permission and freshness. |
| Archive | `/documents`, `/versions`, `/exports`, `/restore-checks` | ACL, malware status, checksum, retention. |
| Integrations | `/integrations`, `/webhooks` | Secret reference, least scope, signature validation. |
| Billing | `/plans`, `/subscriptions`, `/billing-events` | Provider tokenization, idempotent webhook, no card storage. |
| Notifications | `/notifications`, `/preferences` | User scope, safe channels and delivery status. |
| Community | `/community/posts`, `/reports`, `/moderation` | Safeguarding, moderation and tenant/public boundaries. |
| Administration | `/admin/users`, `/audit`, `/security-events`, `/backups` | Separate platform roles, just-in-time access and audit. |

## Acceptance criteria
Before implementation, each route needs request/response schema, HTTP method/status, permission matrix, tenant scope, pagination/filtering, rate limit, audit and tests. Related [API_CONVENTIONS.md](API_CONVENTIONS.md), [FUNCTIONAL_REQUIREMENTS.md](../requirements/FUNCTIONAL_REQUIREMENTS.md).