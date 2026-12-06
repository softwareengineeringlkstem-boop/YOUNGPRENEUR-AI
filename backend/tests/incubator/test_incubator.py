import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[2]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app import create_app
from app.auth.passwords import hash_password
from app.extensions import db
from app.models import User
from app.incubator.models import IncubationIdea, IncubationProject, IncubationTask


def login(client, email, password="A-long-safe-passphrase"):
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200


def test_idea_project_evaluation_and_idor_protection():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        owner = User(email="incubator-owner@example.com", normalized_email="incubator-owner@example.com",
                     password_hash=hash_password("A-long-safe-passphrase"), account_status="active")
        outsider = User(email="incubator-outsider@example.com", normalized_email="incubator-outsider@example.com",
                        password_hash=hash_password("A-long-safe-passphrase"), account_status="active")
        db.session.add_all([owner, outsider])
        db.session.commit()

    owner_client = app.test_client()
    login(owner_client, "incubator-owner@example.com")
    created = owner_client.post("/api/v1/incubator/ideas", json={
        "title": "Community produce subscription", "problem": "Households lack reliable local produce.",
        "proposed_solution": "Coordinate smallholder deliveries.", "intended_customers": "Urban households",
        "target_location": "Nairobi", "industry": "Agriculture", "revenue_hypothesis": "Weekly subscriptions",
        "assumptions": ["Customers prefer weekly delivery."], "risks": ["Supply consistency."]
    })
    assert created.status_code == 201
    idea_id = created.get_json()["idea"]["id"]

    evaluation = owner_client.post(f"/api/v1/incubator/ideas/{idea_id}/evaluate")
    assert evaluation.status_code == 201
    assert evaluation.get_json()["evaluation"]["score_is_success_probability"] is False

    converted = owner_client.post(f"/api/v1/incubator/ideas/{idea_id}/convert", json={})
    assert converted.status_code == 201
    project_id = converted.get_json()["project"]["id"]

    canvas = owner_client.put(f"/api/v1/incubator/projects/{project_id}/business-model", json={
        "canvas": {key: ["Test entry"] for key in ("customer_segments", "value_propositions", "channels",
                   "customer_relationships", "revenue_streams", "key_resources", "key_activities",
                   "key_partnerships", "cost_structure")}
    })
    assert canvas.status_code == 200

    outsider_client = app.test_client()
    login(outsider_client, "incubator-outsider@example.com")
    forbidden = outsider_client.get(f"/api/v1/incubator/projects/{project_id}")
    assert forbidden.status_code == 404


def test_ai_task_requires_approval_and_stage_cannot_auto_advance():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        user = User(email="incubator-workflow@example.com", normalized_email="incubator-workflow@example.com",
                    password_hash=hash_password("A-long-safe-passphrase"), account_status="active")
        db.session.add(user)
        db.session.flush()
        project = IncubationProject(owner_user_id=user.id, created_by_user_id=user.id,
                                    title="Illustrative food project", status="active", visibility="private")
        db.session.add(project)
        db.session.commit()
        project_id = str(project.id)

    client = app.test_client()
    login(client, "incubator-workflow@example.com")

    proposed = client.post(f"/api/v1/incubator/projects/{project_id}/tasks", json={
        "title": "Interview five potential customers", "source": "ai_proposed"
    })
    assert proposed.status_code == 201
    task_id = proposed.get_json()["task"]["id"]
    assert proposed.get_json()["task"]["status"] == "proposed"

    without_approval = client.patch(f"/api/v1/incubator/tasks/{task_id}", json={"status": "completed"})
    assert without_approval.status_code == 409

    approved = client.patch(f"/api/v1/incubator/tasks/{task_id}", json={"approve": True})
    assert approved.status_code == 200
    assert approved.get_json()["task"]["status"] == "not_started"

    blocked_stage = client.post(f"/api/v1/incubator/projects/{project_id}/stages/idea_discovery/complete", json={"note": "Continue"})
    assert blocked_stage.status_code == 409
    assert blocked_stage.get_json()["error"]["code"] == "STAGE_REQUIREMENTS_INCOMPLETE"


def test_revenue_calculation_is_server_side_and_declared_scenario():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        user = User(email="incubator-finance@example.com", normalized_email="incubator-finance@example.com",
                    password_hash=hash_password("A-long-safe-passphrase"), account_status="active")
        db.session.add(user)
        db.session.flush()
        project = IncubationProject(owner_user_id=user.id, created_by_user_id=user.id,
                                    title="Scenario retail project", status="active", visibility="private")
        db.session.add(project)
        db.session.commit()
        project_id = str(project.id)

    client = app.test_client()
    login(client, "incubator-finance@example.com")
    result = client.put(f"/api/v1/incubator/projects/{project_id}/revenue-model", json={
        "currency": "KES", "unit_price": "1000", "variable_cost_per_unit": "400",
        "monthly_fixed_cost": "30000", "assumptions": {"units": "illustrative"}
    })
    assert result.status_code == 200
    scenario = result.get_json()["scenario"]
    assert scenario["contribution_per_unit"] == "600.00"
    assert scenario["break_even_units_per_month"] == 50
