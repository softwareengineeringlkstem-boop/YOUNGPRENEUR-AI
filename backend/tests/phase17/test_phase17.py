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


def test_vault_knowledge_milestone_succession_and_isolation():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "phase17-owner@example.com")
    outsider_id = add_user(app, "phase17-outsider@example.com")
    business_id = add_business(app, owner_id, "PHASE17")
    client = app.test_client()
    login(client, "phase17-owner@example.com")

    vault = client.post("/api/v1/legacy/vaults", json={
        "business_id": business_id, "name": "Corporate Legacy",
        "retention_policy": {"review_required": True},
    })
    assert vault.status_code == 201
    vault_id = vault.get_json()["vault"]["id"]
    document = client.post("/api/v1/legacy/documents", json={
        "business_id": business_id, "vault_id": vault_id,
        "reference": "LEG-001", "title": "Founding charter",
        "category": "governance", "confidentiality": "confidential",
    })
    assert document.status_code == 201

    knowledge = client.post("/api/v1/legacy/knowledge", json={
        "business_id": business_id, "title": "Supplier relationship process",
        "description": "Documents the authorised handover process.", "category": "supplier",
        "importance": "critical",
    })
    assert knowledge.status_code == 201
    milestone = client.post("/api/v1/legacy/milestones", json={
        "business_id": business_id, "title": "First customer",
        "category": "growth", "event_date": "2026-01-15T00:00:00Z",
    })
    assert milestone.status_code == 201
    plan = client.post("/api/v1/legacy/succession/plans", json={
        "business_id": business_id, "name": "CEO Transition",
        "position": "Chief Executive Officer", "criticality": "critical",
    })
    assert plan.status_code == 201
    plan_id = plan.get_json()["plan"]["id"]
    candidate = client.post(f"/api/v1/legacy/succession/plans/{plan_id}/candidates", json={
        "candidate_user_id": owner_id, "readiness_status": "developing",
    })
    assert candidate.status_code == 201

    dashboard = client.get(f"/api/v1/legacy/dashboard?business_id={business_id}")
    assert dashboard.status_code == 200
    assert dashboard.get_json()["dashboard"]["protected_records"] == 1

    client.post("/api/v1/auth/logout")
    login(client, "phase17-outsider@example.com")
    denied = client.get(f"/api/v1/legacy/dashboard?business_id={business_id}")
    assert denied.status_code == 404


def test_ownership_scenario_never_changes_shareholders_and_emergency_is_governed():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "phase17-governance@example.com")
    second_id = add_user(app, "phase17-second@example.com")
    business_id = add_business(app, owner_id, "PHASE17-GOV")
    client = app.test_client()
    login(client, "phase17-governance@example.com")

    scenario = client.post("/api/v1/legacy/ownership-scenarios", json={
        "business_id": business_id, "title": "Founder retirement review",
        "scenario_type": "founder_retirement",
        "proposed_structure": {"parties": ["Founder", "Next generation"]},
    })
    assert scenario.status_code == 201
    assert scenario.get_json()["scenario"]["planning_only"] is True

    emergency = client.post("/api/v1/legacy/emergency/requests", json={
        "business_id": business_id, "reason": "Founder unavailable",
        "requested_scope": {"documents": "restricted"},
    })
    assert emergency.status_code == 201
    emergency_id = emergency.get_json()["request"]["id"]
    self_approve = client.post(f"/api/v1/legacy/emergency/requests/{emergency_id}/approve", json={
        "expires_in_minutes": 30,
    })
    assert self_approve.status_code == 403

    with app.app_context():
        business = db.session.get(Business, uuid.UUID(business_id))
        db.session.add(BusinessMembership(
            business_id=business.id, user_id=uuid.UUID(second_id), membership_status="active",
        ))
        db.session.commit()
    client.post("/api/v1/auth/logout")
    login(client, "phase17-second@example.com")
    approved = client.post(f"/api/v1/legacy/emergency/requests/{emergency_id}/approve", json={
        "expires_in_minutes": 30,
    })
    assert approved.status_code == 200

    client.post("/api/v1/auth/logout")
    login(client, "phase17-governance@example.com")
    activated = client.post(f"/api/v1/legacy/emergency/requests/{emergency_id}/activate", json={})
    assert activated.status_code == 200
    assert activated.get_json()["request"]["scope"]["documents"] == "restricted"


def test_readiness_key_person_risk_backup_and_continuity_records():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "phase17-readiness@example.com")
    business_id = add_business(app, owner_id, "PHASE17-READY")
    client = app.test_client()
    login(client, "phase17-readiness@example.com")

    risk = client.post("/api/v1/legacy/key-person-risks", json={
        "business_id": business_id, "business_function": "Financial reporting",
        "criticality": "critical", "availability_risk": "high",
        "documentation_status": "missing", "backup_count": 0,
    })
    assert risk.status_code == 201
    assert risk.get_json()["risk"]["risk_level"] in {"high", "critical"}

    continuity = client.post("/api/v1/legacy/continuity/plans", json={
        "business_id": business_id, "name": "Core operations continuity",
        "critical_processes": ["payroll", "supplier operations"],
        "recovery_objectives": {"maximum_outage_hours": 24},
    })
    assert continuity.status_code == 201
    backup = client.post("/api/v1/legacy/backups", json={
        "business_id": business_id, "reference": "BKP-001",
        "system_name": "Core database", "backup_at": "2026-12-01T00:00:00Z",
        "evidence": {"location": "configured_backup_provider"},
    })
    assert backup.status_code == 201

    readiness = client.get(f"/api/v1/legacy/readiness?business_id={business_id}")
    assert readiness.status_code == 200
    assert "continuity" in readiness.get_json()["readiness"]["indicators"]
