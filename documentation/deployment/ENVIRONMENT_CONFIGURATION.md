# Environment Configuration and Secrets

**Purpose:** Document environment variables and safe handling. `.env.example` contains placeholders only; there is no real `.env` in Phase 1.

| Variable | Purpose | Handling |
|---|---|---|
| `APP_ENV` | Environment name | Allowlisted values; never infer production from debug. |
| `APP_DEBUG` | Development diagnostics | Must be false in staging/production. |
| `SECRET_KEY` | Flask/session cryptographic secret | Unique random secret per environment; secret manager, rotation plan. |
| `DATABASE_URL` | PostgreSQL connection | TLS/least privilege; redact from logs. |
| `REDIS_URL` | Future queue/cache connection | TLS/auth, separate environment and access. |
| `OPENAI_API_KEY`, `XAI_API_KEY`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY` | Optional server-side provider credentials | Never frontend, docs with real values or localStorage; rotate and budget. |
| `EMAIL_API_KEY`, `SMS_API_KEY`, `WHATSAPP_ACCESS_TOKEN` | Optional communication provider credentials | Scope, environment separation and rotation. |
| `PAYMENT_API_KEY`, `PAYMENT_WEBHOOK_SECRET` | Payment auth and callback verification | Sandbox/production separation; signature verification; never log. |
| `OBJECT_STORAGE_ENDPOINT`, `OBJECT_STORAGE_BUCKET` | Private object store location | Validate trusted endpoint and tenant policy. |
| `OBJECT_STORAGE_ACCESS_KEY`, `OBJECT_STORAGE_SECRET_KEY` | Object storage auth | Least privilege and managed secret service. |
| `SENTRY_DSN` | Optional error monitoring endpoint | Scrub PII/secrets; per environment. |
| `ENCRYPTION_KEY` | Application-level envelope/key reference where needed | Prefer managed KMS; version/rotate; never hardcode. |

## Rules
Use a secret manager in deployed environments; `.env` ignored by Git; `.env.example` only names and blank placeholders; no credentials in frontend, commits, tickets, logs or screenshots. Document rotation/revocation owner. Validate required configuration at startup; fail securely; never print values.

## Acceptance criteria and risks
CI secret scanning; repository check confirms no real secrets; environment-specific key separation; rotation drill. See `.env.example` at repo root and [SECURITY_ARCHITECTURE.md](../security/SECURITY_ARCHITECTURE.md).