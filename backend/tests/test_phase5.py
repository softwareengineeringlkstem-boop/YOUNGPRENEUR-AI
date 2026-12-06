import sys
import uuid
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app import create_app
from app.extensions import db
from app.auth.passwords import hash_password
from app.models import User
from app.models.phase4 import Organization, OrganizationMembership, Business, BusinessMembership
from app.notifications.models import Notification


def test_dashboard_requires_authentication():
    app = create_app("testing")
    response = app.test_client().get("/api/v1/dashboard/overview")
    assert response.status_code == 401


def test_dashboard_and_notification_are_user_scoped():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        user = User(email="shell@example.com", normalized_email="shell@example.com",
                    password_hash=hash_password("A-long-safe-passphrase"), account_status="active",
                    is_active=True)
        db.session.add(user)
        db.session.flush()
        db.session.add(Notification(user_id=user.id, title="Authorized notification",
                                    message="This notification belongs to the test user."))
        db.session.commit()
        user_id = str(user.id)

    client = app.test_client()
    login = client.post("/api/v1/auth/login", json={"email": "shell@example.com", "password": "A-long-safe-passphrase"})
    assert login.status_code == 200

    dashboard = client.get("/api/v1/dashboard/overview")
    assert dashboard.status_code == 200
    assert dashboard.get_json()["summary"]["organization_count"] == 0
    assert dashboard.get_json()["summary"]["business_count"] == 0
    assert dashboard.get_json()["performance"]["status"] == "unavailable"

    notifications = client.get("/api/v1/notifications")
    assert notifications.status_code == 200
    assert len(notifications.get_json()["notifications"]) == 1


def test_search_does_not_return_another_tenant():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        owner_a = User(email="a@example.com", normalized_email="a@example.com",
                       password_hash=hash_password("A-long-safe-passphrase"), account_status="active")
        owner_b = User(email="b@example.com", normalized_email="b@example.com",
                       password_hash=hash_password("A-long-safe-passphrase"), account_status="active")
        db.session.add_all([owner_a, owner_b])
        db.session.flush()
        org_a = Organization(organization_reference="ORG-A-SEARCH", name="Search Alpha", created_by_user_id=owner_a.id)
        org_b = Organization(organization_reference="ORG-B-SEARCH", name="Secret Beta", created_by_user_id=owner_b.id)
        db.session.add_all([org_a, org_b])
        db.session.flush()
        db.session.add_all([
            OrganizationMembership(organization_id=org_a.id, user_id=owner_a.id, membership_status="active"),
            OrganizationMembership(organization_id=org_b.id, user_id=owner_b.id, membership_status="active"),
        ])
        db.session.commit()

    client_a = app.test_client()
    login = client_a.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "A-long-safe-passphrase"})
    assert login.status_code == 200
    response = client_a.get("/api/v1/search?q=Secret")
    assert response.status_code == 200
    assert response.get_json()["results"] == []
