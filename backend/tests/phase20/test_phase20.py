import sys
import uuid
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[2]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app import create_app
from app.auth.passwords import hash_password
from app.extensions import db
from app.models import User, PlatformRole, UserPlatformRole


def add_user(app, email):
    with app.app_context():
        user = User(email=email, normalized_email=email.lower(),
                    password_hash=hash_password("A-long-safe-passphrase"), account_status="active")
        db.session.add(user)
        db.session.commit()
        return str(user.id)


def login(client, email):
    response = client.post("/api/v1/auth/login", json={"email": email, "password": "A-long-safe-passphrase"})
    assert response.status_code == 200


def test_launch_readiness_records_release_and_incident_with_platform_admin():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    admin_id = add_user(app, "phase20-admin@example.com")
    ordinary_id = add_user(app, "phase20-user@example.com")

    with app.app_context():
        admin = db.session.get(User, uuid.UUID(admin_id))
        role = db.session.query(PlatformRole).filter_by(code="platform_admin").first()
        if not role:
            role = PlatformRole(code="platform_admin", name="Platform Administrator")
            db.session.add(role)
            db.session.flush()
        db.session.add(UserPlatformRole(user_id=admin.id, role_id=role.id, assigned_by=admin.id))
        db.session.commit()

    client = app.test_client()
    login(client, "phase20-admin@example.com")
    readiness = client.get("/api/v1/launch/readiness")
    assert readiness.status_code == 200
    assert "deployment" in readiness.get_json()["readiness"]["checks"]
    assert readiness.get_json()["readiness"]["overall_status"] in {"not_ready", "needs_review"}

    check = client.post("/api/v1/launch/readiness/checks", json={
        "category": "security", "name": "Security headers",
        "status": "pass", "evidence": {"tested": True},
    })
    assert check.status_code == 201
    release = client.post("/api/v1/launch/releases", json={
        "version": "1.0.0", "environment": "testing",
        "status": "approved", "migration_head": "d1e2f3a4b5c6",
    })
    assert release.status_code == 201
    incident = client.post("/api/v1/launch/incidents", json={
        "title": "Test incident", "severity": "low",
        "summary": "A documented test incident.",
        "affected_services": ["test"],
    })
    assert incident.status_code == 201

    login(client, "phase20-user@example.com")
    denied = client.get("/api/v1/launch/readiness")
    assert denied.status_code == 403


def test_launch_records_require_authentication():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    client = app.test_client()
    response = client.get("/api/v1/launch/releases")
    assert response.status_code == 401
