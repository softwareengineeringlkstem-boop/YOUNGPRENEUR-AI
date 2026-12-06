# 39 Troubleshooting Guide

- Flask imports unrelated package: run from `backend` and use `.venv/Scripts/python.exe`.
- Missing `SECRET_KEY`: staging/production startup is designed to fail closed.
- Missing `DATABASE_URL`: app factory fails in non-testing environments.
- PostgreSQL unavailable: readiness reports degraded/unavailable; do not claim connection verified.
- Redis unavailable: no live worker test; memory Celery mode may run unit scaffolding only.
- npm script/policy issue: use `npm.cmd` or a reviewed execution policy.
- Vite proxy failure: confirm Flask at `127.0.0.1:5000` and CORS configuration.
- Build asset file scheme 403: test through Vite preview or HTTP server, not direct `file://` delivery.