# User Journeys

**Purpose:** Define target journeys for product discovery and end-to-end verification. Every journey is planned; none is implemented in Phase 1. Dependencies include identity, tenant authorization, accessible UX, privacy controls and domain services.

## J-01 Student learning journey
Discover Academy → age/safeguarding and consent flow as applicable → select institution/course → review learning path → complete lesson/activity → submit assessment → receive feedback → review progress. Acceptance: only authorized learner/instructor sees identifiable progress; content locale and accommodation are respected; no false certificate.

## J-02 Aspiring founder validates an idea
Create an idea workspace → articulate customer problem and assumptions → plan interviews/experiment → record consented evidence → compare sourced research with generated estimates → build canvas/MVP → review a draft plan. Acceptance: provenance, date/geography, assumptions and uncertainty remain visible; user controls export/deletion.

## J-03 Founder launches and operates a business
Create business with configurable jurisdiction/currency/time zone → configure branches/members → create products and approved workflows → record sales/stock/finance events → review reports. Acceptance: tenant context is explicit; ledger rules and approval gates are enforced; demonstration data is never mixed with business records.

## J-04 Employee performs assigned work
Accept invitation → see role/scope → open assigned task → access only related records → update progress/comment → receive notifications. Acceptance: direct API requests to finance/HR/other tenant data are denied absent explicit permission.

## J-05 AI Mentor request
User chooses learning/business context → request is screened for eligibility and rate/cost limits → orchestrator retrieves authorized licensed material → model responds with citations/uncertainty → user rates/corrects output. Acceptance: no unauthorized context; unsupported claims are marked; no real action occurs.

## J-06 AI executive recommendation and approval
Authorized human configures AI role and permission ceiling → executive analyzes permitted records → produces recommendation/draft → policy engine evaluates proposed action → approval is requested if required → human decides → authorized executor performs and verifies → audit/notification. Acceptance: model cannot change authorization; approval binds to exact action and evidence; revocation blocks queued work.

## J-07 Autopilot while browser is closed
Human configures schedule, authorized agent, permitted workflow, limits, escalation and shutdown → server-side worker receives event → policy lookup → permission check → approval check → safe execution → verification → record/audit/notification. Acceptance: no reliance on an open browser; retries are idempotent; failed/uncertain action halts/escalates; emergency pause stops new execution.

## J-08 Historical record retrieval
Authorized user asks a specific historical question → retrieval filters by tenant, ACL, retention and source type → answer links original records/versions → uncertainty or missing coverage is stated. Acceptance: answers cannot reveal restricted records through snippets, embeddings, citations or tool logs.

## J-09 Guardian and learner safeguarding
Guardian authority/consent is established where required → learner receives age-appropriate experience → report/escalation route is visible → guardian rights can be changed/revoked with documented effect. Acceptance: qualified local review confirms lawful age assurance, exceptions and safeguarding process before launch.

## J-10 User exits or requests data rights
User submits verified export/correction/deletion request → controller assesses scope/retention/legal holds → data processors and indexes/backups are addressed under policy → completion/exception explained → audit evidence retained minimally. Acceptance: archive and AI memory do not resurrect erased data; deadlines and jurisdiction-specific rights are configured after legal review.

## Risks and dependencies
Onboarding friction, low bandwidth, device constraints, consent validity, data gaps, provider failures and human approval availability. Validate journeys with users and accessibility testing; define recovery behavior for interrupted flows.

## Related documents
[ACCEPTANCE_CRITERIA.md](ACCEPTANCE_CRITERIA.md), [TESTING_STRATEGY.md](../testing/TESTING_STRATEGY.md), [CHILD_SAFEGUARDING_REQUIREMENTS.md](../privacy/CHILD_SAFEGUARDING_REQUIREMENTS.md), [AI_AUTOPILOT_SPECIFICATION.md](../ai/AI_AUTOPILOT_SPECIFICATION.md).