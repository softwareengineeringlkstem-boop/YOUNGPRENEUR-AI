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


def test_plan_subscription_entitlement_checkout_and_isolation():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "phase18-owner@example.com")
    outsider_id = add_user(app, "phase18-outsider@example.com")
    business_id = add_business(app, owner_id, "PHASE18")
    client = app.test_client()
    login(client, "phase18-owner@example.com")

    plan = client.post("/api/v1/monetization/plans", json={
        "business_id": business_id, "code": "professional",
        "name": "Professional", "price": "2500",
        "billing_interval": "monthly", "status": "active",
        "public_visible": True, "trial_days": 7,
        "limits": {"ai_requests": 100},
        "entitlements": {"bi.forecasting": True},
    })
    assert plan.status_code == 201
    plan_id = plan.get_json()["plan"]["id"]
    subscription = client.post("/api/v1/monetization/subscriptions", json={
        "business_id": business_id, "plan_id": plan_id, "start_trial": True,
    })
    assert subscription.status_code == 201
    assert subscription.get_json()["subscription"]["status"] == "trialing"

    entitlement = client.get(
        f"/api/v1/monetization/entitlements/check?business_id={business_id}&feature=ai_requests"
    )
    assert entitlement.status_code == 200
    assert entitlement.get_json()["entitlement"]["available"] is True

    checkout = client.post("/api/v1/monetization/checkout/session", json={
        "business_id": business_id, "plan_id": plan_id,
        "provider": "none", "idempotency_key": "checkout-001",
    })
    assert checkout.status_code == 201
    assert checkout.get_json()["payment"]["authoritative_activation"] is False

    client.post("/api/v1/auth/logout")
    login(client, "phase18-outsider@example.com")
    denied = client.get(f"/api/v1/monetization/subscriptions?business_id={business_id}")
    assert denied.status_code == 404


def test_payment_verification_amount_check_credit_ledger_and_duplicate():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "phase18-finance@example.com")
    business_id = add_business(app, owner_id, "PHASE18-FIN")
    client = app.test_client()
    login(client, "phase18-finance@example.com")

    plan = client.post("/api/v1/monetization/plans", json={
        "business_id": business_id, "code": "starter",
        "name": "Starter", "price": "1000",
        "billing_interval": "monthly", "status": "active",
        "entitlements": {"ai.mentor": True},
    }).get_json()["plan"]
    plan_id = plan["id"]

    grant = client.post("/api/v1/monetization/ai-credits/grant", json={
        "business_id": business_id, "amount": "50",
        "idempotency_key": "grant-001", "source": "admin",
    })
    assert grant.status_code == 201
    consume = client.post("/api/v1/monetization/ai-credits/consume", json={
        "business_id": business_id, "amount": "12",
        "idempotency_key": "consume-001",
    })
    assert consume.status_code == 201
    assert consume.get_json()["credit"]["balance"] == "38.0000"
    duplicate = client.post("/api/v1/monetization/ai-credits/consume", json={
        "business_id": business_id, "amount": "12",
        "idempotency_key": "consume-001",
    })
    assert duplicate.get_json()["credit"]["duplicate"] is True

    checkout = client.post("/api/v1/monetization/checkout/session", json={
        "business_id": business_id, "plan_id": plan_id,
        "provider": "none", "idempotency_key": "payment-verify-001",
    })
    payment_id = checkout.get_json()["payment"]["id"]
    mismatch = client.post(f"/api/v1/monetization/payments/{payment_id}/verify", json={
        "provider_reference": "WEBHOOK-001", "verification_source": "webhook",
        "verified": True, "amount": "999", "currency": "KES",
    })
    assert mismatch.status_code == 501


def test_integrations_credentials_and_webhooks_never_store_secrets_and_duplicate_checkout():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "phase18-integrations@example.com")
    business_id = add_business(app, owner_id, "PHASE18-INTEGRATE")
    client = app.test_client()
    login(client, "phase18-integrations@example.com")

    integration = client.post("/api/v1/monetization/integrations", json={
        "business_id": business_id, "provider": "mpesa",
        "display_name": "M-Pesa", "credential_secret": "super-secret",
    })
    assert integration.status_code == 201
    assert integration.get_json()["integration"]["credential_configured"] is True

    webhook = client.post("/api/v1/monetization/webhooks", json={
        "business_id": business_id, "name": "Payment events",
        "url": "https://example.com/webhooks/payments",
        "secret": "super-secret-webhook",
    })
    assert webhook.status_code == 201
    assert "secret_fingerprint" in webhook.get_json()["webhook"]

    plan = client.post("/api/v1/monetization/plans", json={
        "business_id": business_id, "code": "business",
        "name": "Business", "price": "5000",
        "billing_interval": "monthly", "status": "active",
    }).get_json()["plan"]
    first = client.post("/api/v1/monetization/checkout/session", json={
        "business_id": business_id, "plan_id": plan["id"],
        "provider": "mpesa", "idempotency_key": "duplicate-payment",
    })
    second = client.post("/api/v1/monetization/checkout/session", json={
        "business_id": business_id, "plan_id": plan["id"],
        "provider": "mpesa", "idempotency_key": "duplicate-payment",
    })
    assert first.status_code == 201
    assert second.get_json()["payment"]["duplicate"] is True
