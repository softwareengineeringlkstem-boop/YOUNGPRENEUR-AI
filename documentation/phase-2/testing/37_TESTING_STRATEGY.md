# 37 Testing Strategy

Test layers: frontend build, Flask app/config, API endpoints, mocked AI gateway, Celery configuration and optional PostgreSQL/Redis integration. Unit tests use pytest and do not call paid services.

PostgreSQL integration is blocked until a separate test database and credentials exist. Redis execution is blocked until Redis is available.

No test passes merely because a file or service configuration exists.