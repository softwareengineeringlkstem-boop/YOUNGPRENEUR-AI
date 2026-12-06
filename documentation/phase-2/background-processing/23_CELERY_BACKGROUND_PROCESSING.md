# 23 Celery Background Processing

Celery 5.7.0 and Redis client 8.2.0 are pinned. `app/automation/celery_app.py` defines UTC, JSON serialization, acknowledgements, retry, timeout and diagnostic task behavior.

Memory broker/backend is the no-external-service test fallback. Real broker execution was not verified because Redis is unavailable. Worker start example:
```powershell
cd backend
.\.venv\Scripts\celery.exe -A app.automation.diagnostic:celery worker --loglevel=INFO
```
Future tasks require idempotency and authorization outside the model.