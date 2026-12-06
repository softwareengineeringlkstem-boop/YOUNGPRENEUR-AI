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


def test_crm_hr_project_and_communication_workflows():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "phase12-owner@example.com")
    business_id = add_business(app, owner_id, "PHASE12")
    client = app.test_client()
    login(client, "phase12-owner@example.com")

    lead = client.post("/api/v1/crm/leads", json={
        "business_id": business_id, "name": "Jane Doe", "company_name": "Acme",
        "email": "jane@example.com", "source": "referral",
    })
    assert lead.status_code == 201
    lead_id = lead.get_json()["lead"]["id"]
    customer = client.post(f"/api/v1/crm/leads/{lead_id}/convert", json={})
    assert customer.status_code == 201

    employee = client.post("/api/v1/hr/employees", json={
        "business_id": business_id, "employee_number": "EMP-001",
        "full_name": "John Doe", "employment_type": "full_time",
    })
    assert employee.status_code == 201

    project = client.post("/api/v1/projects", json={
        "business_id": business_id, "code": "WEB-1", "name": "Website Refresh",
        "start_date": "2026-12-01T00:00:00Z", "end_date": "2027-01-31T00:00:00Z",
    })
    assert project.status_code == 201
    project_id = project.get_json()["project"]["id"]

    milestone = client.post(f"/api/v1/projects/{project_id}/milestones", json={
        "title": "Design approved", "due_date": "2026-12-20T00:00:00Z",
    })
    assert milestone.status_code == 201

    conversation = client.post("/api/v1/communication/conversations", json={
        "business_id": business_id, "title": "Project team", "conversation_type": "project",
        "project_id": project_id,
    })
    assert conversation.status_code == 201
    conversation_id = conversation.get_json()["conversation"]["id"]
    message = client.post(f"/api/v1/communication/conversations/{conversation_id}/messages", json={
        "content": "The project kickoff is complete.",
    })
    assert message.status_code == 201

    dashboard = client.get(f"/api/v1/crm/dashboard?business_id={business_id}")
    assert dashboard.status_code == 200
    assert dashboard.get_json()["dashboard"]["customers"] == 1


def test_phase12_business_isolation():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    owner_id = add_user(app, "phase12-alpha@example.com")
    outsider_id = add_user(app, "phase12-outsider@example.com")
    business_id = add_business(app, owner_id, "ALPHA-P12")
    client = app.test_client()
    login(client, "phase12-outsider@example.com")
    response = client.get(f"/api/v1/projects/dashboard?business_id={business_id}")
    assert response.status_code == 404
