# 11 Backend Configuration

Supported environment names: development, testing, staging and production. Testing uses an isolated SQLite file solely for unit tests. Development/staging/production require `DATABASE_URL` and staging/production require `SECRET_KEY`.

Settings include application metadata, database, Redis, Celery, CORS, rate limit, logs, AI placeholders, storage and monitoring placeholders. Secrets are read from environment values only.

A production startup must never use `APP_DEBUG=true`; no development secret fallback is used for staging/production.