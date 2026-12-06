# Phase and Product Acceptance Criteria

**Purpose:** Define evidence gates for planned work. This document does not record tests as passed. Phase 1 acceptance is evaluated separately in [PHASE_1_COMPLETION_REPORT.md](../roadmap/PHASE_1_COMPLETION_REPORT.md).

## Foundation criteria
- AC-FOUND-01: requirements and module IDs are traceable to tests, designs and owners.
- AC-FOUND-02: no secrets are committed; `.env.example` contains placeholders only.
- AC-FOUND-03: API authorization is server-side and tests include explicit deny cases.
- AC-FOUND-04: tenant and jurisdiction configuration are explicit and cannot default to cross-tenant access.

## Critical scenarios (future end-to-end tests)
1. AC-E2E-01 A user creates a business; membership, tenant ID, configured locale and audit event persist.
2. AC-E2E-02 A user cannot read, change, infer through search/RAG, or export another business's private records.
3. AC-E2E-03 An employee without finance grant cannot view finance APIs, exports, notifications or AI-derived summaries.
4. AC-E2E-04 A student receives an age-appropriate experience under reviewed consent/guardian rules.
5. AC-E2E-05 AI Mentor answers only from authorized knowledge; citations resolve and uncertainty is represented.
6. AC-E2E-06 Replayed/duplicate signed payment webhook does not count a payment twice.
7. AC-E2E-07 AI executive cannot self-elevate, call a non-allowlisted tool or bypass human approval.
8. AC-E2E-08 Purchase exceeding configured limit remains unexecuted pending authorized approval.
9. AC-E2E-09 Scheduled Autopilot executes server-side when browser is closed and honors pause/revocation.
10. AC-E2E-10 Failed jobs retry safely and ultimately surface a dead-letter/escalation record.
11. AC-E2E-11 Historical AI answer cites original accessible records and identifies missing evidence.
12. AC-E2E-12 An archive export passes checksum verification and is restored in a controlled test.

## Release quality gates
- Unit/integration/API and migration tests pass in CI with reviewed coverage for risk-critical services.
- Tenant isolation, RBAC/ABAC, CSRF/XSS/SSRF/upload/webhook and AI prompt-injection tests are reviewed.
- Accessibility review covers keyboard, screen reader semantics, contrast, zoom and mobile layouts.
- Load/performance, recovery, backup restoration and incident exercises meet approved targets.
- Privacy impact, child safeguarding, legal review, provider terms and data processing agreements are approved where applicable.
- UAT has representative users, documented findings and sign-off; unresolved high-severity issues block launch.

## Verification record template
For every criterion capture: ID, build/commit, environment, test method, data/tenant setup, expected result, observed result, artifacts, defect IDs, reviewer and date. “Not run” and “blocked” are distinct from “pass.”

## Risks and dependencies
Some criteria depend on external providers, legal interpretations, accessibility participants and a recoverable staging environment. Do not waive high-impact security/safeguarding gates for schedule convenience.

## Related documents
[END_TO_END_SCENARIOS.md](../testing/END_TO_END_SCENARIOS.md), [QUALITY_ASSURANCE_PLAN.md](../testing/QUALITY_ASSURANCE_PLAN.md), [PHASE_2_HANDOVER.md](../roadmap/PHASE_2_HANDOVER.md).