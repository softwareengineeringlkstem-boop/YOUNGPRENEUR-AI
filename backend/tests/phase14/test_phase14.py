import sys
import uuid
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[2]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app import create_app
from app.ai.gateway.base_provider import AIProviderError, AIResponse
from app.auth.passwords import hash_password
from app.extensions import db
from app.models import User
from app.organizations.models import Organization, OrganizationMembership
from app.businesses.models import Business, BusinessMembership
from app.phase12.models import CRMLead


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


def test_executive_chat_limits_context_and_persists_advisory_response(monkeypatch):
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "phase14-owner@example.com")
    business_id = add_business(app, owner_id, "PHASE14")
    with app.app_context():
        business = db.session.get(Business, uuid.UUID(business_id))
        db.session.add(CRMLead(
            business_id=business.id, name="Private CRM Contact",
            source="referral", status="new", created_by_user_id=uuid.UUID(owner_id),
        ))
        db.session.commit()
    client = app.test_client()
    login(client, "phase14-owner@example.com")
    expanded_access = client.post("/api/v1/phase14/executives", json={
        "business_id": business_id, "role_code": "cfo",
        "data_categories": ["business_profile", "crm_summary"],
    })
    assert expanded_access.status_code == 400
    executive = client.post("/api/v1/phase14/executives", json={
        "business_id": business_id, "role_code": "cfo",
    })
    assert executive.status_code == 201
    executive_id = executive.get_json()["executive"]["id"]
    captured = {}

    def generate(provider, request):
        captured["request"] = request
        return AIResponse("Consider reviewing posted transactions with a human advisor.", "test-model", provider, {})

    monkeypatch.setattr("app.phase14.routes.ai_gateway.generate", generate)
    result = client.post(f"/api/v1/phase14/executives/{executive_id}/chat", json={
        "business_id": business_id, "message": "Summarize what needs attention.",
    })
    assert result.status_code == 201
    assert result.get_json()["advisory_only"] is True
    conversation_id = result.get_json()["conversation_id"]
    assert "finance_summary" in result.get_json()["context_categories"]
    assert "crm_summary" not in captured["request"].prompt
    assert "Private CRM Contact" not in captured["request"].prompt
    assert "not a real officer" in captured["request"].system_prompt
    history = client.get(
        f"/api/v1/phase14/conversations/{conversation_id}/messages?business_id={business_id}"
    )
    assert history.status_code == 200
    assert [message["sender_type"] for message in history.get_json()["messages"]] == ["user", "executive"]

def test_executive_provider_errors_and_business_isolation(monkeypatch):
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "phase14-alpha@example.com")
    add_user(app, "phase14-outsider@example.com")
    business_id = add_business(app, owner_id, "PHASE14-ALPHA")
    client = app.test_client()
    login(client, "phase14-alpha@example.com")
    executive = client.post("/api/v1/phase14/executives", json={
        "business_id": business_id, "role_code": "ceo",
    }).get_json()["executive"]
    def fail_provider(*_args, **_kwargs):
        raise AIProviderError("provider failure")

    monkeypatch.setattr("app.phase14.routes.ai_gateway.generate", fail_provider)
    provider_error = client.post(f"/api/v1/phase14/executives/{executive['id']}/chat", json={
        "business_id": business_id, "message": "Hello",
    })
    assert provider_error.status_code == 503
    client.post("/api/v1/auth/logout")
    login(client, "phase14-outsider@example.com")
    denied = client.get(f"/api/v1/phase14/executives?business_id={business_id}")
    assert denied.status_code == 404


def test_hierarchy_cycle_and_recommendation_self_approval_are_blocked():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "phase14-governance@example.com")
    business_id = add_business(app, owner_id, "PHASE14-GOV")
    client = app.test_client()
    login(client, "phase14-governance@example.com")
    first = client.post("/api/v1/phase14/executives", json={
        "business_id": business_id, "role_code": "ceo",
    }).get_json()["executive"]
    second_response = client.post("/api/v1/phase14/executives", json={
        "business_id": business_id, "role_code": "cfo", "reports_to_id": first["id"],
    })
    assert second_response.status_code == 201
    second = second_response.get_json()["executive"]
    cycle = client.patch(f"/api/v1/phase14/executives/{first['id']}", json={
        "business_id": business_id, "reports_to_id": second["id"],
    })
    assert cycle.status_code == 400
    proposal = client.post("/api/v1/phase14/recommendations", json={
        "business_id": business_id, "executive_id": first["id"],
        "title": "Review operating costs", "description": "Review costs with a human.",
        "evidence": {"source": "human-reviewed"},
    })
    assert proposal.status_code == 201
    recommendation_id = proposal.get_json()["recommendation"]["id"]
    self_approval = client.post(f"/api/v1/phase14/recommendations/{recommendation_id}/accept", json={})
    assert self_approval.status_code == 403

    reviewer_id = add_user(app, "phase14-reviewer@example.com")
    with app.app_context():
        db.session.add(BusinessMembership(
            business_id=uuid.UUID(business_id), user_id=uuid.UUID(reviewer_id),
            membership_status="active",
        ))
        db.session.commit()
    client.post("/api/v1/auth/logout")
    login(client, "phase14-reviewer@example.com")
    accepted = client.post(f"/api/v1/phase14/recommendations/{recommendation_id}/accept", json={
        "comments": "Accepted for human follow-up only.",
    })
    assert accepted.status_code == 200
    assert accepted.get_json()["recommendation"]["advisory_only"] is True
