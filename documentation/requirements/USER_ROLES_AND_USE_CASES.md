# User Roles, Authorization and Use Cases

**Purpose:** Planned identity and authorization model. Roles are contextual grants, never frontend-only display labels. Backend policy enforcement is mandatory. Status: design only.

## User categories and baseline intent
| Category | Typical permitted scope (subject to explicit grant/attributes) |
|---|---|
| Guest | Public content only; no private business data. |
| Student | Own permitted learning progress and assigned course material. |
| Aspiring entrepreneur | Own ideas/incubator workspace. |
| Entrepreneur / Founder / Business owner | Own profile and explicitly managed business; sensitive actions may require separate approval. |
| Director | Governance/strategy information granted for a specific organization; legal authority not inferred from title alone. |
| Administrator | Scoped user/configuration management, separated from financial approval where possible. |
| Employee | Assigned tasks and minimum business information needed for work. |
| Accountant | Granted financial records/functions; payment execution remains separately controlled. |
| Manager | Assigned team/process scope; sensitive domains require additional grants. |
| AI executive / AI assistant | Non-human principal; narrow purpose, tools, data and immutable permission ceiling. |
| Guardian | Only legally/consensually authorized child-account controls and limited information. |
| Instructor / Mentor | Assigned learners/cohorts and relevant coursework/feedback; no unrelated business access. |
| Institutional administrator | Institution tenant setup, cohorts and minimum-necessary reporting. |
| Platform support agent | Case-scoped, time-limited, approved access; no default business browsing. |
| Platform administrator | Operational configuration under separation of duties and detailed audit. |
| Super administrator | Break-glass platform access only; just-in-time approval, reason, alert and review. |

## Authorization model
Combine RBAC role grants with ABAC constraints: active tenant, membership state, resource owner, branch/department, record classification, purpose, age/guardian state, consent, jurisdiction, time, action risk, approval ceiling and relationship to record. Deny by default. Enforce in Flask services and database access; never rely on hidden navigation.

### Permission verbs
View, create, edit, soft-delete/request deletion, export, invite/manage members, approve, execute, configure integrations, view finance, configure AI, manage automation, access archives and administer platform. Deletion, finance, AI tool execution and role grants require explicit policies and audit records. Separation of duties should prevent a requester approving their own high-risk request.

### Baseline domain rules
- Organization owner/admin: manage scoped membership, not automatic access to every sensitive record where purpose/segregation rules apply.
- Finance: separate view, draft, post, approve, reconcile and pay permissions.
- HR: personnel records limited to authorized HR/legal needs; line managers get minimum necessary fields.
- AI: tool and data access are the intersection of user authorization, agent policy and record ACL; user cannot delegate more than their own authority.
- Archives: record ACL and retention apply after archival; support access is not a blanket exception.
- Guardians: authority and visibility are verified, age/jurisdiction-sensitive and revocable; safeguarding review determines exceptions.

## Core use cases
1. **UC-IAM-01 Create account:** register → verify identity/contact as policy requires → accept applicable terms/consents → age/safeguarding decision → establish profile. Alternate: refuse/restrict service if legal basis/eligibility missing.
2. **UC-ORG-01 Create business:** authorized user creates business with jurisdiction/currency/time zone → becomes scoped member → audit event; duplicate/legal verification requirements remain configurable.
3. **UC-ORG-02 Invite team:** admin selects least-privilege role and expiry → invitee accepts → membership recorded → access tested.
4. **UC-INC-01 Validate idea:** founder records hypothesis → attaches source/evidence → assesses assumptions → creates test → results and uncertainty retained.
5. **UC-FIN-01 Approve financial action:** requester submits transaction → policy checks role/limit/segregation → approver reviews evidence → decision recorded → only authorized executor proceeds.
6. **UC-AI-01 Request AI assistance:** gateway resolves identity, tenant, module, purpose, context ACL, model and limits → validates response → offers citations/approval where needed → audit usage.
7. **UC-EXE-01 Configure AI executive:** authorized human selects role/tools/scope/limits → system verifies policy → human activates → monitor/revoke; executive cannot self-elevate.
8. **UC-ARC-01 Retrieve history:** authorized user asks question → retrieval applies ACL/retention → answer cites source records or reports missing evidence.
9. **UC-DATA-01 Exercise rights:** verified request is routed to controller/process owner, scope/deadline tracked, lawful exceptions documented and completion audited.
10. **UC-SUP-01 Support access:** agent requests case-scoped access → approved, time-limited session → alert/audit → automatic expiry/review.

## Risks and acceptance
Role proliferation and ambiguous legal titles may produce excess access. Validate roles with business owners, privacy counsel and security. Acceptance: API tests prove each role's allowed and denied operations, cross-tenant boundaries and approval separation; role changes are auditable and revocable.

## Related documents
[USER_JOURNEYS.md](USER_JOURNEYS.md), [MULTI_TENANT_ARCHITECTURE.md](../architecture/MULTI_TENANT_ARCHITECTURE.md), [SECURITY_ARCHITECTURE.md](../security/SECURITY_ARCHITECTURE.md).