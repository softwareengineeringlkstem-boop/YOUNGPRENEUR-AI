# 30 Render Backend Deployment

`render.yaml` proposes a Python web service from `backend`, Gunicorn startup and `/api/v1/health` health check. `backend/Procfile` and `gunicorn.conf.py` provide alternatives.

Required Render secrets: `SECRET_KEY`, `DATABASE_URL`, `APP_ENV=production`, optional Redis/object/AI variables. Run migrations explicitly before or during a controlled release policy.

Verified locally: dependencies and pytest. Verified remotely: BLOCKED, no Render account/service.