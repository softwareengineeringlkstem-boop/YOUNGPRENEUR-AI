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


def test_double_entry_and_transaction_posting():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "finance-owner@example.com")
    business_id = add_business(app, owner_id, "FINANCE")
    client = app.test_client()
    login(client, "finance-owner@example.com")

    seeded = client.post("/api/v1/finance/accounts/seed", json={"business_id": business_id})
    assert seeded.status_code == 200
    period = client.post("/api/v1/finance/periods", json={
        "business_id": business_id, "name": "2026-12",
        "start_date": "2026-12-01T00:00:00Z", "end_date": "2026-12-31T23:59:59Z",
    })
    assert period.status_code == 201

    accounts = client.get(f"/api/v1/finance/accounts?business_id={business_id}")
    account_map = {row["code"]: row["id"] for row in accounts.get_json()["accounts"]}
    unbalanced = client.post("/api/v1/finance/journals", json={
        "business_id": business_id, "description": "Test entry",
        "entry_date": "2026-12-05T12:00:00Z",
        "lines": [
            {"account_id": account_map["1000"], "debit": "100"},
            {"account_id": account_map["4000"], "credit": "50"},
        ],
    })
    assert unbalanced.status_code == 400
    assert unbalanced.get_json()["error"]["code"] == "UNBALANCED_JOURNAL"

    income = client.post("/api/v1/finance/transactions", json={
        "business_id": business_id, "transaction_type": "income",
        "transaction_date": "2026-12-05T12:00:00Z", "amount": "125.5000",
        "description": "Cash sales", "category_account_id": account_map["4000"],
        "payment_account_id": account_map["1000"], "currency": "KES",
    })
    assert income.status_code == 201
    dashboard = client.get(f"/api/v1/finance/dashboard?business_id={business_id}")
    assert dashboard.status_code == 200
    assert dashboard.get_json()["dashboard"]["revenue"] == "125.5000"
    trial = client.get(f"/api/v1/finance/trial-balance?business_id={business_id}")
    assert trial.status_code == 200
    balances = {row["code"]: row for row in trial.get_json()["trial_balance"]}
    assert balances["1000"]["debit"] == "125.5000"
    assert balances["4000"]["credit"] == "125.5000"


def test_finance_business_isolation():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "finance-alpha@example.com")
    outsider_id = add_user(app, "finance-outsider@example.com")
    business_id = add_business(app, owner_id, "ALPHA-FIN")
    client = app.test_client()
    login(client, "finance-outsider@example.com")
    response = client.get(f"/api/v1/finance/dashboard?business_id={business_id}")
    assert response.status_code == 404
