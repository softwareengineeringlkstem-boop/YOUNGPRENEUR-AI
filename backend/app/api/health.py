"""Health and API discovery endpoints."""

from flask import Blueprint, current_app, jsonify
from sqlalchemy import text


health_blueprint = Blueprint("health", __name__)


@health_blueprint.get("/health")
def health():
    """Return a non-sensitive liveness response."""
    return jsonify(
        status="ok",
        service="YOUNGPRENEUR AI",
        phase="foundation",
    )


@health_blueprint.get("/health/ready")
def ready():
    """Return dependency readiness without exposing connection details."""
    dependencies = {}

    database_url = current_app.config.get("SQLALCHEMY_DATABASE_URI", "")
    if database_url.startswith("sqlite"):
        dependencies["database"] = "available-in-test"
    elif database_url.startswith("postgresql"):
        try:
            from ..extensions import db
            with db.engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            dependencies["database"] = "available"
        except Exception:
            dependencies["database"] = "unavailable"
    else:
        dependencies["database"] = "not-configured"

    redis_url = current_app.config.get("REDIS_URL", "")
    dependencies["redis"] = "disabled" if not redis_url else "optional-not-verified"

    status = "ready" if dependencies["database"] not in {"unavailable", "not-configured"} else "degraded"
    http_status = 200 if status == "ready" else 503
    return jsonify(status=status, dependencies=dependencies), http_status


@health_blueprint.get("/system/info")
def system_info():
    """Return only approved, non-sensitive application metadata."""
    return jsonify(
        name=current_app.config["APP_NAME"],
        version=current_app.config["APP_VERSION"],
        environment=current_app.config["APP_ENV"],
        api_version="v1",
    )
