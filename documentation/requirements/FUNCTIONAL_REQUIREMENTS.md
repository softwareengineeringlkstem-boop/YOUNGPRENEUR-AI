# Functional Requirements Catalogue

**Purpose:** Traceable planned behaviors for YOUNGPRENEUR AI. **Status:** Requirements only. Priorities: P0 essential foundation; P1 high; P2 medium; P3 later. Verification methods: T=test, I=inspection, A=analysis, D=demonstration. Requirement IDs remain stable across revisions.

## Identity, access and tenant
| ID | Priority | Requirement | Verification |
|---|---|---|---|
| FR-AUTH-001 | P0 | A person can register/sign in using an approved secure authentication flow. | T |
| FR-AUTH-002 | P0 | The system can revoke sessions and respond to credential compromise. | T |
| FR-AUTH-003 | P1 | Users can enable supported MFA and recover access safely. | T |
| FR-IAM-001 | P0 | A user can maintain a profile and language/time-zone preferences. | T |
| FR-ORG-001 | P0 | An authorized user can create an organization and business workspace. | T |
| FR-ORG-002 | P0 | A user may hold memberships in multiple tenants and explicitly switch context. | T |
| FR-ORG-003 | P0 | Tenant records are inaccessible cross-tenant absent explicit audited authorization. | T |
| FR-IAM-002 | P0 | Authorized administrators can assign/revoke scoped roles and permissions. | T |
| FR-GOV-001 | P0 | Consent, guardian linkage and age-related controls are recorded and revocable as applicable. | T/I |

## Academy (EDU)
| ID | Priority | Requirement | Verification |
|---|---|---|---|
| FR-EDU-001 | P1 | Learners can access assigned course/lesson content and resume progress. | T |
| FR-EDU-002 | P1 | Educators can assign learning paths, challenges and assessments within their institution. | T |
| FR-EDU-003 | P1 | Assessment attempts, rubric/version and results are traceable. | T |
| FR-EDU-004 | P2 | Tutor guidance uses permitted knowledge and provides source/context limits. | T/evaluation |
| FR-EDU-005 | P2 | Institution analytics restrict personal-level data to authorized need. | T |

## Incubator (INC)
| ID | Priority | Requirement | Verification |
|---|---|---|---|
| FR-INC-001 | P1 | Users can capture, version and organize idea hypotheses. | T |
| FR-INC-002 | P1 | Users can link market/customer evidence to source, date and geography. | T |
| FR-INC-003 | P1 | Generated market estimates distinguish assumptions from sourced evidence. | T |
| FR-INC-004 | P1 | Users can model a business model, MVP and validation experiment. | T |
| FR-INC-005 | P2 | Users can create/export plans and pitch materials from reviewed workspace records. | T |

## Business OS (OPS)
| ID | Priority | Requirement | Verification |
|---|---|---|---|
| FR-BIZ-001 | P1 | Owners can configure business profile, branches, goals and locale. | T |
| FR-FIN-001 | P1 | Authorized users can record transactions using decimal currency values. | T |
| FR-FIN-002 | P1 | The ledger rejects unbalanced journal entries and retains controlled correction history. | T |
| FR-FIN-003 | P1 | Finance permissions can be restricted by function and approval limit. | T |
| FR-INV-001 | P2 | Stock changes are represented by attributable movements and reconcile to quantity. | T |
| FR-SAL-001 | P2 | Sales/orders, line snapshots, returns and refunds have traceable lifecycles. | T |
| FR-CRM-001 | P2 | Customer and lead data has purpose, consent and retention metadata. | T |
| FR-PROC-001 | P2 | Purchase requests, orders, receipt and invoice matching follow approval policy. | T |
| FR-HR-001 | P2 | Restricted employee records and lifecycle actions are access-controlled and audited. | T |
| FR-MKT-001 | P2 | Campaign content/scheduling respects authorization, consent and spend limits. | T |
| FR-PRJ-001 | P2 | Teams can assign work and track task dependencies and milestones. | T |
| FR-AUTO-001 | P2 | Workflow execution is policy-checked, idempotent and recorded independently of browser state. | T |

## AI, executives and autopilot
| ID | Priority | Requirement | Verification |
|---|---|---|---|
| FR-AI-001 | P1 | Authorized users can submit AI requests through a backend provider-independent gateway. | T |
| FR-AI-002 | P1 | The orchestrator retrieves only authorized tenant/context data. | T |
| FR-AI-003 | P1 | Model output is schema/safety validated and usage is recorded. | T |
| FR-AI-004 | P1 | Every executable action is checked by a non-LLM permission/approval engine. | T |
| FR-EXE-001 | P2 | Authorized users can configure, activate, suspend and revoke selected AI executive profiles. | T |
| FR-EXE-002 | P2 | AI executives cannot change their own permission ceiling or claim human authority. | T |
| FR-BRD-001 | P2 | Boardroom recommendations, minutes and decisions distinguish AI proposals from human decisions. | T |
| FR-AUTO-002 | P3 | Autopilot schedules and spending/action limits can be configured, paused and audited. | T |
| FR-AUTO-003 | P3 | Emergency shutdown stops future actions and records cancellation state. | T |

## Intelligence, archives and platform
| ID | Priority | Requirement | Verification |
|---|---|---|---|
| FR-BI-001 | P2 | Reports disclose metric definition, period, data freshness and source. | T |
| FR-ARC-001 | P2 | Authorized archive records support versioning, checksum, export and access control. | T |
| FR-ARC-002 | P2 | Historical AI answers cite accessible original records and disclose missing evidence. | T |
| FR-DATA-001 | P0 | Users can invoke applicable access, correction, export and deletion processes. | T |
| FR-INT-001 | P2 | External integrations use least-scoped credentials and auditable connection state. | T |
| FR-WEB-001 | P2 | Signed, replay-protected payment webhooks are processed idempotently. | T |
| FR-OPS-001 | P0 | Administrators can review security/audit events under least privilege. | T |
| FR-NOTIF-001 | P2 | Users can configure allowed notification channels and preferences. | T |

## Catalogue traceability
The authoritative feature breakdown is [FIVE_PILLARS.md](../product/FIVE_PILLARS.md). Detailed roles/use cases: [USER_ROLES_AND_USE_CASES.md](USER_ROLES_AND_USE_CASES.md). API grouping: [API_ENDPOINT_CATALOGUE.md](../api/API_ENDPOINT_CATALOGUE.md).

## Risks and acceptance
Risk: requirements can be mistaken for shipped functionality. Each implementation must link code/tests to requirement IDs and mark status as planned/in progress/verified. Acceptance: every P0/P1 requirement assigned to a release has an owner, test evidence and required security/privacy review; no requirement is marked done by documentation alone.