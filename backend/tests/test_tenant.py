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
from app.organizations.models import Organization, OrganizationMembership
from app.businesses.models import Business, BusinessMembership


def seed_user(app, email, status="active"):
    with app.app_context():
        user = User(email=email, normalized_email=email.lower(), password_hash=hash_password("A-long-safe-passphrase"), account_status=status)
        db.session.add(user)
        db.session.commit()
        return str(user.id)


def test_two_organizations_are_isolated():
    app = create_app("testing")
    with app.app_context():
        db.create_all()

    user_a = seed_user(app, "owner-a@example.com")
    user_b = seed_user(app, "owner-b@example.com")

    with app.app_context():
        ua = db.session.get(User, uuid.UUID(user_a))
        ub = db.session.get(User, uuid.UUID(user_b))
        org_a = Organization(organization_reference="ORG-TEST-A", name="Organization A", created_by_user_id=ua.id)
        org_b = Organization(organization_reference="ORG-TEST-B", name="Organization B", created_by_user_id=ub.id)
        db.session.add_all([org_a, org_b])
        db.session.flush()
        db.session.add_all([
            OrganizationMembership(organization_id=org_a.id, user_id=ua.id, membership_status="active"),
            OrganizationMembership(organization_id=org_b.id, user_id=ub.id, membership_status="active"),
        ])
        db.session.commit()
        org_a_id = str(org_a.id)
        org_b_id = str(org_b.id)

    client_a = app.test_client()
    client_a.post("/api/v1/auth/login", json={"email": "owner-a@example.com", "password": "A-long-safe-passphrase"})

    response = client_a.get(f"/api/v1/organizations/{org_b_id}")
    assert response.status_code == 404


def test_business_cannot_be_read_by_user_without_membership():
    app = create_app("testing")
    with app.app_context():
        db.create_all()

    owner = seed_user(app, "business-owner@example.com")
    outsider = seed_user(app, "outsider@example.com")

    with app.app_context():
        owner_obj = db.session.get(User, uuid.UUID(owner))
        org = Organization(organization_reference="ORG-BIZ-A", name="Business Org", created_by_user_id=owner_obj.id)
        db.session.add(org)
        db.session.flush()
        db.session.add(OrganizationMembership(organization_id=org.id, user_id=owner_obj.id, membership_status="active"))
        business = Business(business_reference="BUS-BIZ-A", organization_id=org.id, name="Protected Business",
                            created_by_user_id=owner_obj.id)
        db.session.add(business)
        db.session.flush()
        db.session.add(BusinessMembership(business_id=business.id, user_id=owner_obj.id, membership_status="active"))
        db.session.commit()
        business_id = str(business.id)

    outsider_client = app.test_client()
    outsider_client.post("/api/v1/auth/login", json={"email": "outsider@example.com", "password": "A-long-safe-passphrase"})
    response = outsider_client.get(f"/api/v1/businesses/{business_id}")
    assert response.status_code == 404
