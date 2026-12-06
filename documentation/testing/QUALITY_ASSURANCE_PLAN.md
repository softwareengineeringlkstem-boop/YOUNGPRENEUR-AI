# Quality Assurance Plan

**Purpose:** Define quality ownership, lifecycle and evidence expectations for future delivery.

## Quality activities
Requirements review and traceability; architecture/threat/privacy reviews; code review; automated tests; accessibility and usability research; data migration review; integration/provider due diligence; deployment rehearsal; UAT; release checklist; post-release monitoring and defect learning.

## Roles
Product owner accepts scope; engineering owner maintains code/tests; security lead reviews threat controls; privacy/legal reviewer assesses applicable obligations; safeguarding lead reviews youth features; QA owner coordinates test evidence; operations owner approves monitoring/recovery; business owner accepts residual operational risk. One person may cover roles in early team but conflicts/separation risks must be documented.

## Defect management
Severity based on confidentiality, integrity, availability, financial impact, safeguarding, legal impact and affected tenants. Critical/high security, privacy, finance and child-safety defects block release unless formally assessed and approved; legal obligations cannot be waived. Record reproduction, scope, owner, remediation, regression test and disclosure/incident decision.

## Acceptance criteria and risks
Release has requirement traceability, test evidence, open-defect disposition, accessibility review, security/privacy gates, recovery evidence, support readiness and signed owner approval. Risks: schedule pressure, small team, unrepresentative UAT and external provider variability. Related [TESTING_STRATEGY.md](TESTING_STRATEGY.md), [ACCEPTANCE_CRITERIA.md](../requirements/ACCEPTANCE_CRITERIA.md).