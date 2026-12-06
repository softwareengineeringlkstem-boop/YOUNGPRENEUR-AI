# Testing Strategy

**Purpose:** Define quality evidence required before releases. No tests were run in Phase 1; the workspace was empty before documentation creation.

## Test layers
- Unit: validation, domain rules, money arithmetic, permission decisions, workflow state machines.
- Integration: Flask services + PostgreSQL transactions/migrations; Redis/Celery when introduced; storage/provider adapters with sandbox/fakes.
- API: OpenAPI contracts, auth, schema validation, pagination, rate limits, idempotency, errors and tenant denial.
- Frontend: page behavior, form states, theme, responsive navigation and safe rendering.
- E2E: journeys and critical acceptance scenarios in [END_TO_END_SCENARIOS.md](END_TO_END_SCENARIOS.md).
- Database: constraints, migration upgrades, exact decimals, journal balance, RLS if adopted, backup restore.
- Tenant/authorization: positive and negative RBAC/ABAC, cache/search/file/vector/job/export paths.
- AI: task quality, citation grounding, safety, injection, leakage, provider failures, budgets, tool/approval controls.
- Accessibility: automated plus manual WCAG 2.2 AA checks, keyboard/screen reader/contrast/mobile.
- Performance/load: representative journeys, DB/queue/provider bottlenecks, rate/cost behavior; targets TBD.
- Browser compatibility: approved browser/OS matrix.
- Resilience: payment webhook replay, worker retry, outage, restore, disaster recovery.
- Security: SAST/dependency/secret/container scans, DAST, threat-specific testing and independent penetration test.
- UAT: representative learners, founders, operators, educators, guardians and accessibility participants.

## Test data and governance
Use synthetic/anonymized data by default; isolate environments; no production child/financial data in development. Protect fixtures and test credentials. AI evaluation corpus requires license/consent and retention controls.

## Gates and acceptance
Every release requirement has traceable tests and owner; high-impact negative tests are release blockers. Never report pass without actual run output and environment/build reference. See [QUALITY_ASSURANCE_PLAN.md](QUALITY_ASSURANCE_PLAN.md), [SECURITY_TESTING.md](SECURITY_TESTING.md), [AI_EVALUATION_PLAN.md](AI_EVALUATION_PLAN.md).

## Risks and dependencies
Test infrastructure, realistic data, provider sandboxes, device access and security budget. A high test count alone does not establish safety; prioritize consequence and coverage.