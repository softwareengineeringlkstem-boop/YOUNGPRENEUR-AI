# Local Development Guide (Planned)

**Purpose:** Describe the expected developer environment for Phase 2. No project dependencies or services have been installed in Phase 1.

## Target local services
Vite frontend; Flask API; PostgreSQL; optional Redis/Celery when background work is introduced; Git. Use separate local configuration and test-only data. Python and Node versions are to be selected after compatibility verification and pinned. Do not use production credentials or personal data locally.

## Proposed setup sequence
1. Install approved Python and Node runtimes and Git.
2. Clone repository; inspect README and security instructions.
3. Configure virtual environment and package lockfiles.
4. Copy `.env.example` to a local ignored file and fill only local values; never commit it.
5. Start PostgreSQL and apply migrations.
6. Run Flask tests/API locally and Vite development server.
7. Use clearly marked synthetic fixtures; do not expose services publicly.
8. Run lint, unit, integration, secret/dependency and build checks.

## Dependencies and risks
Database service choice, container tooling and exact versions remain Phase 2 decisions. Risk of accidental secrets/data commit. Acceptance: reproducible setup, clean secret scan, working migrations/tests and no live provider dependency for initial development. Related [ENVIRONMENT_CONFIGURATION.md](ENVIRONMENT_CONFIGURATION.md), [CI_CD_PLAN.md](CI_CD_PLAN.md).