"""YOUNGPRENEUR AI Flask application factory."""

import secrets

from flask import Flask
from flask_wtf.csrf import CSRFProtect

from . import models  # register SQLAlchemy models for migrations
from .models import phase4  # register Phase 4 tenant and governance models
from .academy import phase7  # register Phase 7 Academy models
from . import incubator as incubator_models  # register Phase 8 Incubator models
from . import bos as bos_models  # register Phase 9 Business Operating System models
from . import finance as finance_models  # register Phase 10 Finance and Accounting models
from . import inventory_sales as inventory_models  # register Phase 11 inventory models
from . import phase12 as phase12_models  # register Phase 12 CRM, HR, project and communication models
from . import marketing as marketing_models  # register Phase 13 marketing models
from . import phase14 as phase14_models  # register Phase 14 AI executive models
from . import phase15 as phase15_models  # register Phase 15 boardroom and autopilot models
from . import business_intelligence as bi_models  # register Phase 16 BI models
from . import legacy as legacy_models  # register Phase 17 legacy vault models
from . import monetization as monetization_models  # register Phase 18 monetization models
from . import community as community_models  # register Phase 19 community models
from . import launch as launch_models  # register Phase 20 launch readiness models
from .api.auth import auth_blueprint
from .api.consents import consents_blueprint
from .api.errors import register_error_handlers
from .api.health import health_blueprint
from .api.users import users_blueprint
from .organizations.routes import organizations_blueprint
from .businesses.routes import businesses_blueprint
from .invitations.routes import invitations_blueprint
from .ownership.routes import ownership_blueprint
from .branches.routes import branches_blueprint
from .departments.routes import departments_blueprint
from .teams.routes import teams_blueprint
from .tenancy.routes import tenancy_blueprint
from .permissions.tenant import init_tenant_guard
from .auth.csrf import csrf_blueprint
from .config.settings import load_settings
from .extensions import db, migrate
from .extensions.cors import init_cors
from .extensions.limiter import limiter
from .security.logging import configure_logging
from .api.context import context_blueprint
from .notifications.models import Notification
from .notifications.routes import notifications_blueprint
from .dashboard.routes import dashboard_blueprint
from .search.routes import search_blueprint
from .ai.routes import ai_blueprint
from .academy.routes import academy_blueprint
from .incubator.routes import incubator_blueprint
from .bos.routes import bos_blueprint
from .finance.routes import finance_blueprint
from .inventory_sales.routes import inventory_blueprint
from .phase12.routes import phase12_blueprint
from .marketing.routes import marketing_blueprint
from .phase14.routes import phase14_blueprint
from .phase15.routes import phase15_blueprint
from .business_intelligence.routes import business_intelligence_blueprint
from .legacy.routes import legacy_blueprint
from .monetization.routes import monetization_blueprint
from .community.routes import community_blueprint
from .launch.routes import launch_blueprint
from .security.headers import init_security_headers

csrf = CSRFProtect()

def create_app(config_name: str | None = None) -> Flask:
    """Create and configure a Flask application instance."""
    app = Flask(__name__)
    settings = load_settings(config_name)
    secret_key = settings.secret_key
    if not secret_key:
        if settings.app_env in {"production", "staging"}:
            raise RuntimeError("SECRET_KEY is required for staging and production")
        secret_key = secrets.token_hex(32)

    database_url = settings.database_url
    if settings.testing:
        database_url = "sqlite:///:memory:"
    elif not database_url:
        raise RuntimeError("DATABASE_URL is required")

    app.config.from_mapping(
        APP_NAME=settings.app_name,
        APP_ENV=settings.app_env,
        APP_VERSION=settings.app_version,
        APP_DEBUG=settings.app_debug,
        TESTING=settings.testing,
        SECRET_KEY=secret_key,
        
        FRONTEND_URL=(settings.frontend_url or "http://127.0.0.1:5173").rstrip("/"),
        SMTP_HOST=settings.smtp_host,
        SMTP_PORT=settings.smtp_port,
        SMTP_USERNAME=settings.smtp_username,
        SMTP_PASSWORD=settings.smtp_password,
        MAIL_FROM=settings.mail_from,

        SQLALCHEMY_DATABASE_URI=database_url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        CORS_ORIGINS=settings.cors_origins,
        LOG_LEVEL=settings.log_level,
        REDIS_URL=settings.redis_url,
        CELERY_BROKER_URL=settings.celery_broker_url,
        CELERY_RESULT_BACKEND=settings.celery_result_backend,
        SENTRY_DSN=settings.sentry_dsn,
        STORAGE_PROVIDER=settings.storage_provider,
        STORAGE_ENDPOINT=settings.storage_endpoint,
        STORAGE_BUCKET=settings.storage_bucket,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="None",
        SESSION_COOKIE_SECURE=settings.app_env in {"staging", "production"},
        SESSION_COOKIE_PATH="/",
        PERMANENT_SESSION_LIFETIME=28800,
        WTF_CSRF_TIME_LIMIT=3600,
        WTF_CSRF_SSL_STRICT=settings.app_env in {"staging", "production"},
        WTF_CSRF_ENABLED=not settings.testing,
    )

    db.init_app(app)
    migrate.init_app(app, db)
    
    init_security_headers(app)
    init_tenant_guard(app)

    csrf.init_app(app)

    app.register_blueprint(health_blueprint, url_prefix="/api/v1")
    app.register_blueprint(auth_blueprint, url_prefix="/api/v1")
    app.register_blueprint(users_blueprint, url_prefix="/api/v1")
    app.register_blueprint(consents_blueprint, url_prefix="/api/v1")
    app.register_blueprint(csrf_blueprint, url_prefix="/api/v1")
    app.register_blueprint(organizations_blueprint, url_prefix="/api/v1")
    app.register_blueprint(businesses_blueprint, url_prefix="/api/v1")
    app.register_blueprint(invitations_blueprint, url_prefix="/api/v1")
    app.register_blueprint(ownership_blueprint, url_prefix="/api/v1")
    app.register_blueprint(branches_blueprint, url_prefix="/api/v1")
    app.register_blueprint(departments_blueprint, url_prefix="/api/v1")
    app.register_blueprint(teams_blueprint, url_prefix="/api/v1")
    app.register_blueprint(tenancy_blueprint, url_prefix="/api/v1")
    app.register_blueprint(context_blueprint, url_prefix="/api/v1")
    app.register_blueprint(notifications_blueprint, url_prefix="/api/v1")
    app.register_blueprint(dashboard_blueprint, url_prefix="/api/v1")
    app.register_blueprint(search_blueprint, url_prefix="/api/v1")
    app.register_blueprint(ai_blueprint, url_prefix="/api/v1")
    app.register_blueprint(academy_blueprint, url_prefix="/api/v1")
    app.register_blueprint(incubator_blueprint, url_prefix="/api/v1")
    app.register_blueprint(bos_blueprint, url_prefix="/api/v1")
    app.register_blueprint(finance_blueprint, url_prefix="/api/v1")
    app.register_blueprint(inventory_blueprint, url_prefix="/api/v1")
    app.register_blueprint(phase12_blueprint, url_prefix="/api/v1")
    app.register_blueprint(marketing_blueprint, url_prefix="/api/v1")
    app.register_blueprint(phase14_blueprint, url_prefix="/api/v1")
    app.register_blueprint(phase15_blueprint, url_prefix="/api/v1")
    app.register_blueprint(business_intelligence_blueprint, url_prefix="/api/v1")
    app.register_blueprint(legacy_blueprint, url_prefix="/api/v1")
    app.register_blueprint(monetization_blueprint, url_prefix="/api/v1")
    app.register_blueprint(community_blueprint, url_prefix="/api/v1")
    app.register_blueprint(launch_blueprint, url_prefix="/api/v1")

    for bp_name in list(app.blueprints):
        csrf.exempt(app.blueprints[bp_name])

    @app.get("/")
    def api_root():
        return {
            "name": settings.app_name,
            "service": "YOUNGPRENEUR AI",
            "api": "/api/v1",
            "health": "/api/v1/health",
        }

    init_cors(app)
    limiter.init_app(app)
    configure_logging(app)

    register_error_handlers(app)

    return app
