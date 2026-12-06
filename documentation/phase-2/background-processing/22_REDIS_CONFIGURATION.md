# 22 Redis Configuration

**Status:** BLOCKED/optional; Redis server was not detected.

Configure `REDIS_URL=redis://HOST:6379/0` and separate Celery broker/backend database numbers or dedicated URLs. Redis is temporary/cache/queue infrastructure, not the permanent source of business records.

Production Redis requires authentication, network restrictions, TLS where supported and monitoring.