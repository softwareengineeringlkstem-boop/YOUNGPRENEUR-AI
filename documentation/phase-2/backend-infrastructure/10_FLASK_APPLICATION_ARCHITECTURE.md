# 10 Flask Application Architecture

The Flask app uses `create_app(config_name=None)` in `backend/app/__init__.py`. Blueprints are registered beneath `/api/v1`. Extensions are initialized centrally without circular imports.

Initial layers:
- `app/config`: Pydantic settings.
- `app/extensions`: SQLAlchemy/Migrate/CORS/Limiter.
- `app/api`: health, system and error handlers.
- `app/ai`: provider-independent abstractions.
- `app/automation`: Celery foundation.
- `app/storage`: local storage abstraction.

No business domain module is implemented.