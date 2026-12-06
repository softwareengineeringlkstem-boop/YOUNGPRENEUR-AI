# Technical Stack Specification

**Status:** Stack constraints are confirmed by the product owner; versions and service vendors remain open until Phase 2 compatibility checks. **Purpose:** Prevent unauthorized framework substitutions.

## Required primary stack
| Layer | Required technology and conventions |
|---|---|
| Frontend | HTML5, CSS3, vanilla JavaScript, Vite. Each HTML page contains core HTML, `<style>` and page `<script type="module">`; reusable JS/assets may be shared. No React/Vue/Angular/Next.js. |
| Backend | Python Flask, application factory, Flask Blueprints, SQLAlchemy ORM, Alembic or Flask-Migrate, Pydantic validation, REST APIs and OpenAPI/Swagger documentation. |
| Database | PostgreSQL primary store; UUID where suitable, foreign keys, unique constraints, indexes, migrations, transactions, exact decimal currency, JSONB only justified, pgvector future/subject to security. |
| AI | Provider-independent backend gateway; initial priority OpenAI then xAI/Grok. Future Gemini, Anthropic and local model adapters. |
| Infrastructure | Git/GitHub, Vercel frontend, Render Flask, PostgreSQL, Redis/Celery, S3-compatible object storage, Cloudflare, Sentry and OpenTelemetry are proposed—not all required or purchased in Phase 1. |

## Supporting tools (selection pending)
Python formatting/lint/type/test tools and frontend lint/build/accessibility/security checks should be chosen in Phase 2 after checking current supported versions and team workflows. Dependency versions must be pinned/lockfile-managed where appropriate and scanned. Do not select or claim compatibility without verifying actual releases.

## Integration principles
Adapters isolate vendor APIs. Credentials are server-side, least-scope, environment-specific, rotatable and never exposed in frontend code. External webhooks require signature verification, replay defenses and idempotent processing. Provider availability, price, location and terms must be re-verified at procurement time.

## Dependencies and risks
Flask serverless/long-running worker fit, PostgreSQL hosting, Vercel-to-Render CORS/session model, pgvector operations, Redis availability, Python/Node version compatibility and regional data handling require Phase 2 proof-of-concept.

## Acceptance criteria
Build and deployment use the specified stack; no undocumented primary-store/framework change; lockfiles and security checks are maintained; environment parity is documented.

## Related documents
[FRONTEND_ARCHITECTURE.md](FRONTEND_ARCHITECTURE.md), [BACKEND_ARCHITECTURE.md](BACKEND_ARCHITECTURE.md), [INTEGRATION_CATALOGUE.md](../integrations/INTEGRATION_CATALOGUE.md).