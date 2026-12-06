# Target Users and Personas

**Purpose:** Identify user categories, needs and constraints for discovery and design. These are planning personas, not validated research findings.

## User segments
| Segment | Needs / key actions | Risks and design implications |
|---|---|---|
| Student / young learner | Learn fundamentals, complete guided activities, track progress | Age-appropriate content, privacy, safeguarding and guardian controls where applicable |
| Aspiring entrepreneur | Explore problems, evaluate ideas, research customers, plan an MVP | Evidence labels, accessible language, no guarantee of commercial success |
| Founder / entrepreneur | Validate, launch, manage goals, teams and business records | Clear separation of personal and business data |
| SME / established business owner | Coordinate finance, stock, sales, customers and reporting | Reliable records, permissions, auditability and export |
| Employee / specialist | Complete assigned work and access permitted operational information | Least privilege and employer visibility transparency |
| Accountant / professional adviser | Review approved financial and business records | Explicit client authorization, scoped access and professional boundaries |
| Instructor / mentor | Deliver learning, assignments, feedback and mentorship | Learner privacy, institution boundaries and safe communication |
| Guardian | Manage eligible child account consents and safeguards | Verify authority, limited visibility, consent withdrawal and escalation routes |
| Institutional administrator | Configure cohorts, courses, staff and institution reporting | Tenant separation and minimum necessary learner data |
| Platform support / administrator | Resolve support or platform issues | Just-in-time access, approval, immutable audit trail and separation of duties |

## Jobs to be validated
- Learn a relevant business skill and apply it to a real, appropriately scoped challenge.
- Turn an idea into testable assumptions and distinguish evidence from estimates.
- Run a business with records that can be reconciled, exported and reviewed.
- Ask an AI assistant for contextual help without granting it unrestricted authority.
- Find historical decisions and supporting source records.

## Access model assumptions
Users authenticate as individuals, then act within an explicitly selected organization/business context. Memberships, attributes, role grants, record ownership, age/safeguarding state, purpose and jurisdiction may constrain access. Backend authorization is authoritative; frontend visibility is only a usability aid.

## Research and dependencies
Validate segments through interviews and co-design in Kenya, including youth, guardians, educators, founders, SMEs and accessibility needs. Determine language, device/connectivity, financial literacy and digital safety needs without collecting unnecessary sensitive data.

## Risks
Personas can stereotype or conceal accessibility needs. Avoid assuming stable internet, device type, literacy, business maturity or guardian availability. Review child experience with qualified safeguarding and legal advisers.

## Acceptance criteria
- Each primary segment maps to one or more journeys and requirements.
- Research gaps and assumptions remain explicit until validated.
- Personas do not imply that planned functions are currently available.

## Related documents
[USER_JOURNEYS.md](../requirements/USER_JOURNEYS.md), [USER_ROLES_AND_USE_CASES.md](../requirements/USER_ROLES_AND_USE_CASES.md), [CHILD_SAFEGUARDING_REQUIREMENTS.md](../privacy/CHILD_SAFEGUARDING_REQUIREMENTS.md).