# Production Deployment Plan

**Purpose:** Gate future production launch. Proposed Vercel frontend, Render Flask API/workers, managed PostgreSQL/Redis, S3-compatible storage and Cloudflare services are subject to due diligence and not deployed.

## Preflight
Approved architecture/region and data-transfer review; verified domain/DNS ownership; TLS; managed secrets and rotation; separate least-privilege accounts; production config with debug off; CORS/CSRF/session review; rate limits; backup/restore; migration and rollback; monitoring/alerts; support/incident rota; AI/provider budgets and kill switch; payment sandbox/live certification as applicable; privacy notices, DPA, ODPC/DPIA/legal review; accessibility/UAT; security assessment and high-risk remediation.

## Release and verification
Build immutable artifact; versioned release; deploy API/frontend; run backward-compatible migration; health/readiness and synthetic smoke checks; validate auth/tenant isolation; verify logs omit secrets; verify webhook signatures/idempotency; check error/latency/queue/cost alerts; staged rollout; human release owner approval.

## Rollback
Feature flag/traffic rollback for application; database restore/forward-fix according to migration plan; suspend workers/integrations and revoke keys if unsafe; preserve evidence; communicate impact. Never retry ambiguous payments blindly.

## Open decisions, risks and acceptance
Hosting region, domain, DNS, SLO/RPO/RTO, support schedule, legal approvals and provider contracts unresolved. Acceptance: signed checklist and accountable owner for each gate; no launch solely because deployment succeeds. Related [DEPLOYMENT_ARCHITECTURE.md](../architecture/DEPLOYMENT_ARCHITECTURE.md), [PHASE_2_HANDOVER.md](../roadmap/PHASE_2_HANDOVER.md).