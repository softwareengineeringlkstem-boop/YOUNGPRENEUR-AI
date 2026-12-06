# Non-Functional Requirements

**Purpose:** Quality, security and operational constraints for future releases. **Status:** Planned; quantitative targets are open until user/load research and hosting decisions.

| ID | Priority | Requirement and verification expectation |
|---|---|---|
| NFR-SEC-001 | P0 | Provider credentials and encryption secrets are backend-only, secret-managed, rotated and never shipped to browser code or committed. Secret scanning and build inspection. |
| NFR-SEC-002 | P0 | Every sensitive API action enforces server-side authentication, authorization and tenant scope. Negative authorization tests. |
| NFR-SEC-003 | P0 | Inputs, uploads, webhooks and external URLs are validated against injection, malware, SSRF, replay and resource-abuse risks. Security tests. |
| NFR-SEC-004 | P0 | Sensitive actions, approvals, access changes and AI tool calls are attributable and auditable. Audit tests/review. |
| NFR-PRIV-001 | P0 | Personal data collection is minimized, purpose-linked, retained only per approved policy, and supports rights workflows. Privacy review/tests. |
| NFR-SAFE-001 | P0 | Child access is gated by a reviewed age/safeguarding design, appropriate content and guardian controls where required. Independent safeguarding review. |
| NFR-AI-001 | P0 | Model output cannot grant permissions or bypass independent authorization/approval controls. Adversarial tests. |
| NFR-AI-002 | P1 | Material AI claims identify evidence, assumptions, limitations and uncertainty; RAG respects source ACLs. Evaluation. |
| NFR-REL-001 | P1 | Background jobs are idempotent, retry-bounded, observable and recoverable from a dead-letter state. Failure injection. |
| NFR-DATA-001 | P0 | Financial authoritative amounts use exact decimal storage and UTC timestamps; migrations are reversible or have documented recovery. Database tests. |
| NFR-DATA-002 | P1 | Tenant isolation is enforced in application queries and evaluated for PostgreSQL RLS where appropriate. Cross-tenant tests. |
| NFR-AVAIL-001 | P1 | Availability and recovery objectives are approved per service before production; no unsupported uptime promise. SLO and DR evidence. |
| NFR-PERF-001 | P1 | API/page performance budgets are defined from representative user journeys and tested under realistic load before launch. Numeric targets TBD. |
| NFR-ACCESS-001 | P1 | Core flows target WCAG 2.2 AA, keyboard access, semantic structure, readable contrast and reduced motion. Automated plus manual audit. |
| NFR-PORT-001 | P1 | Users can export records in documented portable formats, with checksums and access controls. Restore/export test. |
| NFR-I18N-001 | P1 | User-facing dates, number formats, currency, locale and jurisdiction are configurable; no Kenya-only assumptions embedded in common logic. Review/tests. |
| NFR-COMPAT-001 | P1 | Responsive browser UX supports agreed current browser versions; matrix approved before release. |
| NFR-MAINT-001 | P0 | Modular Flask Blueprints, typed validation boundaries, migrations, code review and automated quality checks are required. CI evidence. |
| NFR-OBS-001 | P1 | Logs/metrics/traces omit secrets and minimize personal data; security and service health events are monitorable. Review/tests. |
| NFR-COST-001 | P1 | AI/provider usage can be attributed, rate-limited, budgeted and stopped at configured thresholds. Cost-control tests. |

## Dependencies and risks
Targets depend on traffic profiles, hosting, support commitments, data residency and budget. Accessibility requires user testing; availability and recovery cannot be stated until architecture and operational ownership are selected. Legal retention and localization decisions require qualified review.

## Acceptance criteria
Release plans assign measurable thresholds to applicable requirements; evidence is attached to tests/reviews. “Not measured” is not equivalent to pass. Related: [TESTING_STRATEGY.md](../testing/TESTING_STRATEGY.md), [SECURITY_ARCHITECTURE.md](../security/SECURITY_ARCHITECTURE.md), [ACCESSIBILITY.md](../ui-ux/ACCESSIBILITY.md).