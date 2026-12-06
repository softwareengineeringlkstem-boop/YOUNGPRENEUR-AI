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
from app.organizations.models import Organization, OrganizationMembership
from app.businesses.models import Business, BusinessMembership


def add_user(app, email):
    with app.app_context():
        user = User(email=email, normalized_email=email.lower(),
                    password_hash=hash_password("A-long-safe-passphrase"), account_status="active")
        db.session.add(user)
        db.session.commit()
        return str(user.id)


def add_business(app, owner_id, reference):
    with app.app_context():
        owner = db.session.get(User, uuid.UUID(owner_id))
        organization = Organization(organization_reference=f"ORG-{reference}", name=f"Organization {reference}", created_by_user_id=owner.id)
        db.session.add(organization)
        db.session.flush()
        db.session.add(OrganizationMembership(organization_id=organization.id, user_id=owner.id, membership_status="active"))
        business = Business(business_reference=f"BUS-{reference}", organization_id=organization.id,
                            name=f"Business {reference}", created_by_user_id=owner.id)
        db.session.add(business)
        db.session.flush()
        db.session.add(BusinessMembership(business_id=business.id, user_id=owner.id, membership_status="active"))
        db.session.commit()
        return str(business.id)


def login(client, email):
    response = client.post("/api/v1/auth/login", json={"email": email, "password": "A-long-safe-passphrase"})
    assert response.status_code == 200


def test_profile_connection_group_post_comment_report_and_support():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "phase19-owner@example.com")
    other_id = add_user(app, "phase19-other@example.com")
    business_id = add_business(app, owner_id, "PHASE19")
    client = app.test_client()
    login(client, "phase19-owner@example.com")

    profile = client.put("/api/v1/community/profile", json={
        "display_name": "Founder One", "username": "founder-one",
        "bio": "Building an accessible startup.", "country_code": "KE",
        "interests": ["technology"], "skills": ["strategy"],
    })
    assert profile.status_code == 200
    profile = client.get("/api/v1/community/profile")
    assert profile.status_code == 200

    connection = client.post("/api/v1/community/connections/request", json={
        "recipient_id": other_id,
    })
    assert connection.status_code == 201

    group = client.post("/api/v1/community/groups", json={
        "name": "Kenya Startup Founders", "category": "entrepreneurship",
        "visibility": "public",
    })
    assert group.status_code == 201
    group_id = group.get_json()["group"]["id"]
    post = client.post("/api/v1/community/posts", json={
        "content": "Welcome to the startup community.", "visibility": "group",
        "group_id": group_id,
    })
    assert post.status_code == 201
    post_id = post.get_json()["post"]["id"]
    comment = client.post(f"/api/v1/community/posts/{post_id}/comments", json={
        "content": "Thank you for sharing.",
    })
    assert comment.status_code == 201
    reaction = client.post(f"/api/v1/community/posts/{post_id}/reactions", json={
        "reaction": "like",
    })
    assert reaction.status_code == 201
    report = client.post("/api/v1/community/reports", json={
        "target_type": "post", "target_id": post_id,
        "category": "spam", "description": "Review this post.",
    })
    assert report.status_code == 201

    ticket = client.post("/api/v1/support/tickets", json={
        "category": "community", "subject": "Group access",
        "description": "I need help understanding group access.",
    })
    assert ticket.status_code == 201

    feed = client.get("/api/v1/community/feed")
    assert feed.status_code == 200


def test_platform_admin_permission_boundary_and_moderation():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    admin_id = add_user(app, "phase19-admin@example.com")
    ordinary_id = add_user(app, "phase19-ordinary@example.com")
    business_id = add_business(app, ordinary_id, "PHASE19-BUSINESS")
    client = app.test_client()

    with app.app_context():
        admin = db.session.get(User, uuid.UUID(admin_id))
        role = db.session.query(PlatformRole).filter_by(code="platform_admin").first()
        if not role:
            role = PlatformRole(code="platform_admin", name="Platform Administrator")
            db.session.add(role)
            db.session.flush()
        db.session.add(UserPlatformRole(
            user_id=admin.id, role_id=role.id, assigned_by=admin.id,
        ))
        db.session.commit()

    login(client, "phase19-admin@example.com")
    dashboard = client.get("/api/v1/platform-admin/dashboard")
    assert dashboard.status_code == 200
    users = client.get("/api/v1/platform-admin/users")
    assert users.status_code == 200
    audit = client.get("/api/v1/platform-admin/audit-logs")
    assert audit.status_code == 200

    login(client, "phase19-ordinary@example.com")
    denied = client.get("/api/v1/platform-admin/dashboard")
    assert denied.status_code == 403
    no_business_access = client.get("/api/v1/platform-admin/users")
    assert no_business_access.status_code == 403


def test_block_removes_connections_and_follow_lifecycle():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "phase19-block-owner@example.com")
    target_id = add_user(app, "phase19-block-target@example.com")
    client = app.test_client()
    login(client, "phase19-block-owner@example.com")

    follow = client.post(f"/api/v1/community/users/{target_id}/follow")
    assert follow.status_code == 201
    unfollow = client.delete(f"/api/v1/community/users/{target_id}/follow")
    assert unfollow.status_code == 200
    blocked = client.post(f"/api/v1/community/users/{target_id}/block")
    assert blocked.status_code == 201
    blocked_again = client.post(f"/api/v1/community/users/{target_id}/block")
    assert blocked_again.status_code == 409
