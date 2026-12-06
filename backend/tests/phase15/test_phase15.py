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


def test_boardroom_meeting_decision_action_and_isolation():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "phase15-owner@example.com")
    outsider_id = add_user(app, "phase15-outsider@example.com")
    business_id = add_business(app, owner_id, "PHASE15")
    client = app.test_client()
    login(client, "phase15-owner@example.com")

    boardroom = client.post("/api/v1/phase15/boardrooms", json={
        "business_id": business_id, "name": "Board of Directors",
        "quorum_rules": {"source": "draft charter", "minimum_attendance": None},
        "voting_rules": {"source": "draft charter", "formula": None},
    })
    assert boardroom.status_code == 201
    member = client.post("/api/v1/phase15/members", json={
        "business_id": business_id, "participant_type": "human",
        "name": "A Human Director", "role": "Independent Director",
    })
    assert member.status_code == 201
    meeting = client.post("/api/v1/phase15/meetings", json={
        "business_id": business_id, "reference": "BM-001",
        "title": "Quarterly board meeting", "scheduled_at": "2026-12-15T09:00:00Z",
        "end_at": "2026-12-15T11:00:00Z", "agenda": ["Strategy", "Risk"],
    })
    assert meeting.status_code == 201
    meeting_id = meeting.get_json()["meeting"]["id"]
    pack = client.get(f"/api/v1/phase15/meetings/{meeting_id}/pack?business_id={business_id}")
    assert pack.status_code == 200
    assert "missing_information" in pack.get_json()["board_pack"]["traceability"]

    decision = client.post("/api/v1/phase15/decisions", json={
        "business_id": business_id, "reference": "BD-001",
        "title": "Approve operating plan", "description": "Human review required.",
        "category": "strategic", "evidence": {"source": "management_report"},
        "alternatives": ["Delay", "Proceed"], "ai_analysis": {"status": "advisory"},
    })
    assert decision.status_code == 201
    decision_id = decision.get_json()["decision"]["id"]
    self_decision = client.post(f"/api/v1/phase15/decisions/{decision_id}/approve", json={
        "comments": "Owner attempting self-approval",
    })
    assert self_decision.status_code == 403

    action = client.post("/api/v1/phase15/actions", json={
        "business_id": business_id, "reference": "BA-001",
        "title": "Prepare implementation checklist",
    })
    assert action.status_code == 201

    client.post("/api/v1/auth/logout")
    login(client, "phase15-outsider@example.com")
    denied = client.get(f"/api/v1/phase15/dashboard?business_id={business_id}")
    assert denied.status_code == 404


def test_governed_autopilot_test_execution_approval_and_kill_switch():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "phase15-auto-owner@example.com")
    business_id = add_business(app, owner_id, "PHASE15-AUTO")
    client = app.test_client()
    login(client, "phase15-auto-owner@example.com")

    config = client.put("/api/v1/phase15/autopilot/config", json={
        "business_id": business_id, "mode": "controlled", "authority_level": 3,
        "allowed_actions": ["create_task", "create_notification"],
    })
    assert config.status_code == 200
    rule = client.post("/api/v1/phase15/automation-rules", json={
        "business_id": business_id, "name": "Create internal task",
        "trigger": {"type": "task_overdue"}, "conditions": {"operator": "AND"},
        "action": {"type": "create_task", "title": "Resolve overdue task"},
        "risk_classification": "low", "authority_level": 3,
        "approval_required": False, "test_mode": True,
    })
    assert rule.status_code == 201
    rule_id = rule.get_json()["rule"]["id"]
    test_run = client.post(f"/api/v1/phase15/automation-rules/{rule_id}/execute", json={
        "idempotency_key": "test-run-001",
    })
    assert test_run.status_code == 201
    assert test_run.get_json()["execution"]["result"]["executed"] is False

    duplicate = client.post(f"/api/v1/phase15/automation-rules/{rule_id}/execute", json={
        "idempotency_key": "test-run-001",
    })
    assert duplicate.get_json()["execution"]["duplicate"] is True

    kill = client.post("/api/v1/phase15/autopilot/emergency-suspension", json={
        "business_id": business_id, "activate": True, "reason": "Security review",
    })
    assert kill.status_code == 200
    blocked = client.post(f"/api/v1/phase15/automation-rules/{rule_id}/execute", json={
        "idempotency_key": "kill-switch-run",
    })
    assert blocked.get_json()["execution"]["status"] == "suspended"


def test_prohibited_action_cannot_be_created_and_off_mode_blocks_execution():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "phase15-safety-owner@example.com")
    business_id = add_business(app, owner_id, "PHASE15-SAFETY")
    client = app.test_client()
    login(client, "phase15-safety-owner@example.com")

    prohibited = client.post("/api/v1/phase15/automation-rules", json={
        "business_id": business_id, "name": "Forbidden bank transfer",
        "trigger": {"type": "scheduled"},
        "conditions": {},
        "action": {"type": "transfer_money"},
    })
    assert prohibited.status_code == 400

    rule = client.post("/api/v1/phase15/automation-rules", json={
        "business_id": business_id, "name": "Safe notification",
        "trigger": {"type": "scheduled"},
        "conditions": {},
        "action": {"type": "create_notification", "message": "Internal only"},
        "approval_required": False,
    })
    assert rule.status_code == 201
    rule_id = rule.get_json()["rule"]["id"]
    with app.app_context():
        from app.phase15.models import AutomationRule
        row = db.session.get(AutomationRule, uuid.UUID(rule_id))
        row.status = "active"
        db.session.commit()
    blocked = client.post(f"/api/v1/phase15/automation-rules/{rule_id}/execute", json={
        "idempotency_key": "off-mode-run",
    })
    assert blocked.status_code == 201
    assert blocked.get_json()["execution"]["status"] == "rejected"
