# Security Testing Plan

**Purpose:** Define planned security verification; no scans, penetration tests or security certification were performed in Phase 1.

## Continuous checks
Secret detection; dependency and license review; SAST (candidate Semgrep/Bandit/Ruff where suitable); frontend npm audit; container/image scan (e.g. Trivy when relevant); migration/config review; OpenAPI security review. Verify scanner configuration, suppressions and ownership.

## Dynamic and manual tests
Authentication/recovery/session; IDOR and cross-tenant access; RBAC/ABAC bypass; SQLi/XSS/CSRF/SSRF; mass assignment; upload traversal/malware; webhook forgery/replay; rate/DoS; CORS/CSP; admin/support abuse; secrets/logging; data export/deletion; RLS/pool reuse; queue/job replay; backup restore; AI injection and data exfiltration. OWASP ZAP is a candidate, not an assurance.

## AI-specific security tests
Indirect prompt injection in uploaded/OCR documents, citation spoofing, ACL filtering, cross-tenant vector search, tool schema fuzzing, approval payload tampering/replay, self-elevation requests, agent suspension, cost exhaustion and output XSS.

## Process and acceptance
Scope and authorization for penetration test; fix severity by risk; no production test without explicit approval; report findings securely; retest remediation; maintain residual risk register. Acceptance: no unresolved critical/high finding without formal owner and risk approval; tenant/approval controls have automated regression tests.

## Dependencies and risks
Security assessor, staging parity, vendor sandbox and safe test data. Related [THREAT_MODEL.md](../security/THREAT_MODEL.md), [TESTING_STRATEGY.md](TESTING_STRATEGY.md).