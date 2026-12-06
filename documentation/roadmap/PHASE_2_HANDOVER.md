# Phase 2 Handover

**Purpose:** Transfer the Phase 1 planning baseline into a controlled implementation kickoff. Phase 2 has not started.

## Objective
Establish secure, reproducible development and staging foundations for the required Vite + vanilla frontend and Flask/PostgreSQL backend without implementing later product modules as if complete.

## Exact next objectives and order
1. Product owner reviews Phase 1 documentation, confirms initial pilot users/use case and resolves scope questions.
2. Select engineering owners and establish GitHub repository/access/branch/review policy; preserve this planning baseline.
3. Decide and verify current Python/Node versions, Vite/Flask dependency versions, linters/test tools and lockfile policy.
4. Validate hosting/data region choices and vendor terms/costs; determine whether local containers are appropriate.
5. Implement minimal project skeleton only: Vite config, HTML landing shell with inline styles/script; Flask application factory, health endpoint, config profiles, requirements/lock strategy and error handling. No fake product interactions.
6. Establish PostgreSQL local/staging connection, migration tooling, safe environment configuration and secret scanning; do not model every future domain yet.
7. Configure CI for build, lint, unit tests, dependency/secret scans and migration smoke test.
8. Define authentication/session, tenant model, privacy and safeguarding decisions before Phase 3; do not collect real child/business data.
9. Add minimal observability, database backup/restore proof and environment documentation.
10. Run architecture/security review and document Phase 2 exit evidence.

## Files/modules to implement first
Root `README.md`, `.gitignore`, `.env.example`, root/frontend package manifests and Vite config; `frontend/index.html` plus only required shared utilities; `backend/requirements.txt`, `backend/run.py`, `backend/app/__init__.py` factory, configuration, extensions, health API and initial test; migration bootstrap; GitHub workflow only after repository policy approval. Exact layout may be adapted with ADR.

## Dependencies and decisions
Hosting region/vendor availability and contracts; domain/DNS; authentication/session; Python/Node versions; CI service; database and local orchestration; named technical/security/privacy/safeguarding owners; approved cost ceiling; pilot scope. No production secrets should be shared in documentation/chat.

## Risks
Premature implementation of broad modules; accidental live credential use; cross-origin session design; overcomplicated scaffolding; lack of support ownership; data transfer and legal uncertainty.

## Phase 2 acceptance criteria
- A new developer can reproducibly build/run frontend and backend locally using documented safe steps.
- Flask factory and Vite build work; no React-family framework or stack substitution.
- PostgreSQL connection/migration smoke and test setup are repeatable.
- CI blocks on failing tests, secret/dependency findings according to policy.
- `.env.example` contains placeholders only; no `.env` committed.
- Staging is isolated with test-only credentials; no real user data.
- Health/monitoring, backup/restore smoke, error handling and rollback documented.
- Phase 2 security/privacy/architecture decisions are recorded; no claim of product features beyond skeleton.

## Related documents
[LOCAL_DEVELOPMENT_GUIDE.md](../deployment/LOCAL_DEVELOPMENT_GUIDE.md), [CI_CD_PLAN.md](../deployment/CI_CD_PLAN.md), [20_PHASE_DEVELOPMENT_ROADMAP.md](20_PHASE_DEVELOPMENT_ROADMAP.md), [PHASE_1_COMPLETION_REPORT.md](PHASE_1_COMPLETION_REPORT.md).