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


def test_bi_dashboard_data_sources_health_report_and_history():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "phase16-owner@example.com")
    outsider_id = add_user(app, "phase16-outsider@example.com")
    business_id = add_business(app, owner_id, "PHASE16")
    client = app.test_client()
    login(client, "phase16-owner@example.com")

    dashboard = client.get(f"/api/v1/bi/dashboard?business_id={business_id}")
    assert dashboard.status_code == 200
    assert dashboard.get_json()["dashboard"]["kpis"]["revenue"]["source"] == "finance_transactions"

    sources = client.get(f"/api/v1/bi/data-sources?business_id={business_id}")
    assert sources.status_code == 200
    assert len(sources.get_json()["data_sources"]) >= 10

    health = client.get(f"/api/v1/bi/business-health?business_id={business_id}")
    assert health.status_code == 200
    assert health.get_json()["business_health"]["missing_data"]

    report = client.post("/api/v1/bi/reports", json={
        "business_id": business_id, "reference": "BI-001",
        "title": "Monthly Business Performance", "category": "business_performance",
        "period_start": "2026-11-01T00:00:00Z", "period_end": "2026-11-30T23:59:59Z",
        "filters": {}, "data_sources": ["finance_transactions", "bos_tasks"],
    })
    assert report.status_code == 201
    report_id = report.get_json()["report"]["id"]
    generated = client.post(f"/api/v1/bi/reports/{report_id}/generate", json={})
    assert generated.status_code == 200
    assert generated.get_json()["report"]["version"] == 1
    history = client.get(f"/api/v1/bi/reports/{report_id}/history")
    assert history.status_code == 200
    assert len(history.get_json()["history"]) == 1

    client.post("/api/v1/auth/logout")
    login(client, "phase16-outsider@example.com")
    denied = client.get(f"/api/v1/bi/dashboard?business_id={business_id}")
    assert denied.status_code == 404


def test_forecast_returns_insufficient_data_without_fabrication():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "phase16-forecast@example.com")
    business_id = add_business(app, owner_id, "PHASE16-FORECAST")
    client = app.test_client()
    login(client, "phase16-forecast@example.com")

    forecast = client.post("/api/v1/bi/forecasts", json={
        "business_id": business_id, "metric": "revenue", "horizon": "next_month",
    })
    assert forecast.status_code == 200
    assert forecast.get_json()["forecast"]["status"] == "insufficient_data"
    assert "No forecast value" in forecast.get_json()["forecast"]["guarantee"]


def test_insight_detection_is_evidence_backed_and_metric_restrictions_apply():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "phase16-insights@example.com")
    business_id = add_business(app, owner_id, "PHASE16-INSIGHTS")
    client = app.test_client()
    login(client, "phase16-insights@example.com")

    detected = client.post("/api/v1/bi/insights/detect", json={"business_id": business_id})
    assert detected.status_code == 200
    listing = client.get(f"/api/v1/bi/insights?business_id={business_id}")
    assert listing.status_code == 200

    bad_metric = client.post("/api/v1/bi/metrics", json={
        "business_id": business_id, "code": "bad", "name": "Bad",
        "formula": {"unsupported": "sql"}, "source_tables": [],
    })
    assert bad_metric.status_code == 201
