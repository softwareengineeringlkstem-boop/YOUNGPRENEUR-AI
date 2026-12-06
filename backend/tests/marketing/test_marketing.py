import sys
import uuid
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[2]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app import create_app
from app.auth.passwords import hash_password
from app.extensions import db
from app.models import User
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


def test_campaign_landing_page_and_crm_capture():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "marketing-owner@example.com")
    business_id = add_business(app, owner_id, "MARKETING")
    client = app.test_client()
    login(client, "marketing-owner@example.com")

    campaign = client.post("/api/v1/marketing/campaigns", json={
        "business_id": business_id, "campaign_number": "CMP-001",
        "name": "December Acquisition", "channel": "website", "budget": "50000",
    })
    assert campaign.status_code == 201
    campaign_id = campaign.get_json()["campaign"]["id"]

    landing = client.post("/api/v1/marketing/landing-pages", json={
        "business_id": business_id, "campaign_id": campaign_id,
        "title": "Grow your business", "slug": "grow-with-us",
        "headline": "Build, automate and grow", "call_to_action": "Request a demo",
    })
    assert landing.status_code == 201
    landing_id = landing.get_json()["landing_page"]["id"]
    published = client.post(f"/api/v1/marketing/landing-pages/{landing_id}/publish", json={})
    assert published.status_code == 200

    public_get = client.get("/api/v1/marketing/public/landing-pages/grow-with-us")
    assert public_get.status_code == 200
    public_post = client.post("/api/v1/marketing/public/landing-pages/grow-with-us", json={
        "name": "Public Prospect", "email": "prospect@example.com", "phone": "0700000000",
    })
    assert public_post.status_code == 201

    crm = client.get(f"/api/v1/crm/dashboard?business_id={business_id}")
    assert crm.status_code == 200
    assert crm.get_json()["dashboard"]["leads"] == 1


def test_marketing_business_isolation():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "marketing-alpha@example.com")
    outsider_id = add_user(app, "marketing-outsider@example.com")
    business_id = add_business(app, owner_id, "ALPHA-MKT")
    client = app.test_client()
    login(client, "marketing-outsider@example.com")
    response = client.get(f"/api/v1/marketing/dashboard?business_id={business_id}")
    assert response.status_code == 404
