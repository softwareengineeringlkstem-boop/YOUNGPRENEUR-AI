# Threat Model

**Purpose:** Identify principal assets, attack surfaces, misuse cases and planned mitigations. Initial STRIDE-style planning; requires iterative review as architecture evolves.

## Assets
Credentials/sessions; child and guardian data; organization/business records; financial/HR/customer data; AI prompts, memory and provider keys; documents and archives; payment/webhook state; audit logs; backups; source code/dependencies.

## Threat actors and surfaces
External attackers, malicious/compromised users, curious insiders, compromised vendors, automated bots and prompt-injection content. Surfaces: browser/API, login/recovery, multi-tenant queries, file upload/download, RAG/search, AI tools, webhooks, integrations, worker queue, admin/support tools, CI/CD and backup/restore.

## Threats and controls
| Threat | Example impact | Planned controls and verification |
|---|---|---|
| Account takeover / weak password | Private records/actions exposed | Strong password hashing, MFA, rate limits, secure recovery, session revocation, alerting; auth abuse tests. |
| Session theft / CSRF / XSS | User-context actions | Secure cookie/session design, CSRF defense, CSP, output encoding, no unsafe HTML, short-lived/revocable sessions; browser tests. |
| Unauthorized data access / tenant leakage | Business confidentiality breach | RBAC/ABAC, tenant-scoped queries, RLS evaluation, non-enumerating errors, cross-tenant tests on all surfaces. |
| SQL injection / mass assignment | Data compromise or privilege change | Parameterized ORM, schema allowlists, no direct model binding, code scans and security tests. |
| SSRF / malicious upload | Internal service access or malware | Egress allowlists, safe URL fetch, size/type limits, scanning/quarantine, private object store; adversarial tests. |
| API key theft / webhook forgery | Provider spend or forged payments | Secret vault, rotation, signature verification, timestamps/replay protection, idempotency and spend caps. |
| Prompt injection / RAG leakage | Exfiltration or unsafe tool call | Treat retrieved content as untrusted, ACL filters, tool allowlists, output validation, external approval engine and red-team tests. |
| Unauthorized financial action | Loss/fraud | Separation of duties, amount limits, exact-action approvals, reconciliation and no AI independent transfer. |
| Background job abuse/replay | Duplicated/unauthorized side effects | Authenticated event, idempotency, bounded retries, reauthorization before execute, dead-letter monitoring. |
| Insider misuse | Privacy or financial abuse | Least privilege, just-in-time support, dual control, audit alerts, access review and incident response. |
| DoS / cost exhaustion | Service degradation/financial loss | Rate/concurrency/provider budgets, queue limits, circuit breakers, abuse monitoring and load testing. |
| Backup compromise | Bulk disclosure or destruction | Encryption, separate credentials/accounts, immutability where suitable, access alerts and isolated restore tests. |

## Residual risks and acceptance
Mitigations reduce risk, not eliminate it. Assign likelihood/impact/owner and treatment in [RISK_REGISTER.md](../roadmap/RISK_REGISTER.md). Acceptance requires threat-model review before each high-risk feature, test evidence for mitigations and executive sign-off of residual high risks.

## Related documents
[SECURITY_ARCHITECTURE.md](SECURITY_ARCHITECTURE.md), [AI_SECURITY.md](AI_SECURITY.md), [INCIDENT_RESPONSE_PLAN.md](INCIDENT_RESPONSE_PLAN.md).