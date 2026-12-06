"""Phase 20 production-readiness and incident REST APIs."""

import os
import uuid
from datetime import datetime, timezone

from flask import Blueprint, current_app, jsonify, request
from sqlalchemy import text

from ..auth.session_service import get_current_session
from ..extensions import db
from ..models import AuditLog, PlatformRole, User, UserPlatformRole
from .models import ProductionReadinessCheck, ReleaseRecord, IncidentRecord

launch_blueprint = Blueprint("launch", __name__)


def _uuid(value):
    try:
        return uuid.UUID(str(value))
    except (TypeError, ValueError):
        return None


def _body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, (jsonify(error={"code": "VALIDATION_ERROR", "message": "A JSON object is required"}), 400)
    if len(request.get_data(cache=True)) > 65536:
        return None, (jsonify(error={"code": "PAYLOAD_TOO_LARGE", "message": "Request body is too large"}), 413)
    return data, None


def _error(code, message, status):
    return jsonify(error={"code": code, "message": message}), status


def _current_admin():
    current = get_current_session()
    if not current:
        return None, _error("UNAUTHENTICATED", "Authentication is required", 401)
    user = db.session.get(User, current.user_id)
    if not user or not user.is_active or user.deleted_at:
        return None, _error("UNAUTHENTICATED", "Authentication is required", 401)
    codes = {
        row.code for row in db.session.query(PlatformRole.code).join(
            UserPlatformRole, PlatformRole.id == UserPlatformRole.role_id
        ).filter(UserPlatformRole.user_id == user.id).all()
    }
    if not codes.intersection({"platform_admin", "platform_super_admin"}):
        return None, _error("FORBIDDEN", "Platform administration is required", 403)
    return user, None


def _audit(actor_id, event_type, target_id=None, metadata=None):
    db.session.add(AuditLog(
        actor_user_id=actor_id,
        target_user_id=None,
        event_type=event_type,
        outcome="success",
        safe_metadata=metadata or {},
    ))


@launch_blueprint.get("/launch/readiness")
def readiness():
    admin, error = _current_admin()
    if error:
        return error
    database_url = current_app.config.get("SQLALCHEMY_DATABASE_URI", "")
    database_status = "unknown"
    if database_url.startswith("sqlite"):
        database_status = "test_only"
    elif database_url.startswith("postgresql"):
        try:
            with db.engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            database_status = "available"
        except Exception:
            database_status = "unavailable"
    else:
        database_status = "not_configured"

    payment_configured = any([
        os.getenv("MPESA_CONSUMER_KEY"),
        os.getenv("FLUTTERWAVE_SECRET_KEY"),
        os.getenv("PAYSTACK_SECRET_KEY"),
        os.getenv("STRIPE_SECRET_KEY"),
    ])
    ai_configured = bool(
        os.getenv("OPENAI_API_KEY") or os.getenv("XAI_API_KEY")
    )
    environment = current_app.config.get("APP_ENV", "development")
    checks = {
        "database": {
            "status": "pass" if database_status == "available" else "blocker",
            "evidence": {"database": database_status},
        },
        "migrations": {
            "status": "review",
            "evidence": {"migration_head": "d1e2f3a4b5c6",
                         "clean_upgrade": "run_during_release_validation"},
        },
        "security_headers": {
            "status": "pass",
            "evidence": {"headers": ["nosniff", "frame-ancestors", "referrer-policy",
                                     "permissions-policy"]},
        },
        "authentication": {
            "status": "pass",
            "evidence": {"session_model": "database-backed opaque sessions",
                         "csrf": "enabled outside testing"},
        },
        "payment": {
            "status": "pass" if payment_configured else "blocked",
            "evidence": {"sandbox_provider_configured": payment_configured,
                         "live_verification": "not_verified"},
        },
        "ai": {
            "status": "pass" if ai_configured else "review",
            "evidence": {"external_ai_credentials": ai_configured,
                         "mock_provider_available": True},
        },
        "backups": {
            "status": "blocked",
            "evidence": {"configured": False,
                         "restoration_tested": False},
        },
        "deployment": {
            "status": "blocker",
            "evidence": {"frontend_production_deployment": "not_verified",
                         "backend_production_deployment": "not_verified",
                         "production_postgresql": "not_verified",
                         "https": "not_verified"},
        },
        "monitoring": {
            "status": "review",
            "evidence": {"application_logging": "configured",
                         "alerts": "not_verified",
                         "sentry_configured": bool(current_app.config.get("SENTRY_DSN"))},
        },
    }
    statuses = [row["status"] for row in checks.values()]
    overall = "not_ready" if "blocker" in statuses or "blocked" in statuses else "needs_review"
    if not statuses or all(status == "pass" for status in statuses):
        overall = "ready"
    return jsonify(readiness={
        "overall_status": overall,
        "environment": environment,
        "checks": checks,
        "calculated_at": datetime.now(timezone.utc).isoformat(),
        "disclaimer": "This report records verified implementation and explicitly identifies unverified launch dependencies.",
    })


@launch_blueprint.route("/launch/readiness/checks", methods=["GET", "POST"])
def readiness_checks():
    admin, error = _current_admin()
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(ProductionReadinessCheck).order_by(
            ProductionReadinessCheck.checked_at.desc()
        ).limit(200).all()
        return jsonify(checks=[{
            "id": str(row.id), "category": row.category, "name": row.name,
            "status": row.status, "evidence": row.evidence,
            "checked_at": row.checked_at.isoformat(),
        } for row in rows])
    data, error = _body()
    if error:
        return error
    category = str(data.get("category") or "").strip()[:48]
    name = str(data.get("name") or "").strip()[:180]
    status = str(data.get("status") or "").strip()
    evidence = data.get("evidence", {})
    if not category or not name or status not in {"pass", "review", "blocked", "blocker"}:
        return _error("VALIDATION_ERROR", "category, name and valid status are required", 400)
    if not isinstance(evidence, dict):
        return _error("VALIDATION_ERROR", "evidence must be a JSON object", 400)
    row = ProductionReadinessCheck(
        category=category, name=name, status=status,
        evidence=evidence, reviewed_by_user_id=admin.id,
    )
    db.session.add(row)
    _audit(admin.id, "production_readiness_check_recorded", target_id=row.id,
           metadata={"category": category, "status": status})
    db.session.commit()
    return jsonify(check={"id": str(row.id), "category": row.category,
                          "name": row.name, "status": row.status}), 201


@launch_blueprint.route("/launch/releases", methods=["GET", "POST"])
def releases():
    admin, error = _current_admin()
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(ReleaseRecord).order_by(ReleaseRecord.created_at.desc()).limit(100).all()
        return jsonify(releases=[{
            "id": str(row.id), "version": row.version,
            "environment": row.environment, "status": row.status,
            "migration_head": row.migration_head,
            "created_at": row.created_at.isoformat(),
        } for row in rows])
    data, error = _body()
    if error:
        return error
    version = str(data.get("version") or "").strip()[:64]
    environment = str(data.get("environment") or "").strip()
    status = str(data.get("status") or "").strip()
    if not version or environment not in {"development", "testing", "staging", "production"}:
        return _error("VALIDATION_ERROR", "Valid version and environment are required", 400)
    if status not in {"draft", "approved", "deploying", "deployed", "rolled_back", "failed"}:
        return _error("VALIDATION_ERROR", "Invalid release status", 400)
    row = ReleaseRecord(
        version=version, environment=environment, status=status,
        migration_head=str(data.get("migration_head") or "")[:64] or None,
        notes=str(data.get("notes") or "")[:8000] or None,
        created_by_user_id=admin.id,
    )
    db.session.add(row)
    _audit(admin.id, "release_record_created", target_id=row.id,
           metadata={"version": version, "environment": environment, "status": status})
    db.session.commit()
    return jsonify(release={"id": str(row.id), "version": row.version,
                            "environment": row.environment,
                            "status": row.status}), 201


@launch_blueprint.route("/launch/incidents", methods=["GET", "POST"])
def incidents():
    admin, error = _current_admin()
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(IncidentRecord).order_by(IncidentRecord.created_at.desc()).limit(100).all()
        return jsonify(incidents=[{
            "id": str(row.id), "title": row.title, "severity": row.severity,
            "status": row.status, "summary": row.summary,
            "affected_services": row.affected_services,
            "created_at": row.created_at.isoformat(),
            "resolved_at": row.resolved_at.isoformat() if row.resolved_at else None,
        } for row in rows])
    data, error = _body()
    if error:
        return error
    title = str(data.get("title") or "").strip()[:180]
    summary = str(data.get("summary") or "").strip()[:8000]
    severity = str(data.get("severity") or "").strip()
    affected = data.get("affected_services", [])
    if not title or not summary or severity not in {"low", "medium", "high", "critical"}:
        return _error("VALIDATION_ERROR", "title, summary and valid severity are required", 400)
    if not isinstance(affected, list):
        return _error("VALIDATION_ERROR", "affected_services must be a list", 400)
    now = datetime.now(timezone.utc)
    row = IncidentRecord(
        title=title, severity=severity, status="open", summary=summary,
        affected_services=affected,
        timeline=[{"at": now.isoformat(), "event": "incident_record_created"}],
        created_by_user_id=admin.id,
    )
    db.session.add(row)
    _audit(admin.id, "incident_record_created", target_id=row.id,
           metadata={"severity": severity})
    db.session.commit()
    return jsonify(incident={"id": str(row.id), "title": row.title,
                             "severity": row.severity, "status": row.status}), 201
