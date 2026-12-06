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


def login(client, email):
    response = client.post("/api/v1/auth/login", json={"email": email, "password": "A-long-safe-passphrase"})
    assert response.status_code == 200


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


def test_business_isolation_and_objective_key_result():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "bos-owner@example.com")
    outsider_id = add_user(app, "bos-outsider@example.com")
    business_id = add_business(app, owner_id, "ALPHA")

    owner = app.test_client()
    login(owner, "bos-owner@example.com")
    objective = owner.post("/api/v1/business-os/objectives", json={
        "business_id": business_id, "title": "Improve customer retention", "framework": "okr",
        "priority": "high", "target_date": "2027-01-31T00:00:00Z"
    })
    assert objective.status_code == 201
    objective_id = objective.get_json()["objective"]["id"]

    key_result = owner.post(f"/api/v1/business-os/objectives/{objective_id}/key-results", json={
        "title": "Repeat purchase rate", "target_value": "75", "current_value": "25", "unit": "percent"
    })
    assert key_result.status_code == 201

    outsider = app.test_client()
    login(outsider, "bos-outsider@example.com")
    response = outsider.get(f"/api/v1/business-os/businesses/{business_id}")
    assert response.status_code == 404


def test_workflow_executes_and_ai_task_requires_approval():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "bos-workflow-owner@example.com")
    business_id = add_business(app, owner_id, "WORKFLOW")

    client = app.test_client()
    login(client, "bos-workflow-owner@example.com")
    workflow = client.post("/api/v1/business-os/workflows", json={
        "business_id": business_id, "name": "Request review",
        "steps": [{"type": "start", "name": "Start"}, {"type": "approval", "name": "Manager review"}, {"type": "end", "name": "Complete"}]
    })
    assert workflow.status_code == 201
    workflow_id = workflow.get_json()["workflow"]["id"]

    published = client.post(f"/api/v1/business-os/workflows/{workflow_id}/publish")
    assert published.status_code == 200
    instance = client.post(f"/api/v1/business-os/workflows/{workflow_id}/execute")
    assert instance.status_code == 201

    proposed = client.post("/api/v1/business-os/tasks", json={
        "business_id": business_id, "title": "Review overdue supplier record",
        "source": "ai_proposed", "priority": "high"
    })
    assert proposed.status_code == 201
    assert proposed.get_json()["task"]["status"] == "awaiting_approval"
    task_id = proposed.get_json()["task"]["id"]

    approved = client.patch(f"/api/v1/business-os/tasks/{task_id}", json={"approve": True})
    assert approved.status_code == 200
    assert approved.get_json()["task"]["status"] == "not_started"


def test_process_self_approval_is_forbidden_and_review_is_audited():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "bos-process-owner@example.com")
    business_id = add_business(app, owner_id, "PROCESS")

    client = app.test_client()
    login(client, "bos-process-owner@example.com")
    process = client.post("/api/v1/business-os/processes", json={
        "business_id": business_id, "name": "Customer complaint handling", "process_code": "CC-001",
        "description": "Illustrative complaint process", "steps": [{"name": "Receive complaint"}, {"name": "Review and respond"}]
    })
    assert process.status_code == 201
    process_id = process.get_json()["process"]["id"]

    submitted = client.post(f"/api/v1/business-os/processes/{process_id}/submit-review")
    assert submitted.status_code == 200
    approval_id = submitted.get_json()["approval_id"]

    forbidden = client.post(f"/api/v1/business-os/approvals/{approval_id}/approve", json={"comments": "self approval"})
    assert forbidden.status_code == 403

    activity = client.get(f"/api/v1/business-os/activity?business_id={business_id}")
    assert activity.status_code == 200
    assert any(row["event_type"] == "process_submitted_for_review" for row in activity.get_json()["activity"])
