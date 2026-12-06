import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[2]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app import create_app
from app.auth.passwords import hash_password
from app.extensions import db
from app.models import User
from app.academy.models import AcademyCourse, AcademyEnrollment
from app.academy.assessments import AcademyAssessment, AcademyQuestion


def test_objective_assessment_hides_key_and_scores_owner_attempt():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        user = User(email="academy-learner@example.com", normalized_email="academy-learner@example.com",
                    password_hash=hash_password("A-long-safe-passphrase"), account_status="active")
        db.session.add(user)
        db.session.flush()
        course = AcademyCourse(title="Test course", slug="test-course", status="published", visibility="public")
        db.session.add(course)
        db.session.flush()
        db.session.add(AcademyEnrollment(user_id=user.id, course_id=course.id, enrollment_source="self", status="active"))
        assessment = AcademyAssessment(course_id=course.id, title="Test quiz", pass_mark=60, max_attempts=2, status="published")
        db.session.add(assessment)
        db.session.flush()
        question = AcademyQuestion(assessment_id=assessment.id, question_type="single_choice",
                                   question_text="What is revenue?", options=["Sales income", "Profit"],
                                   correct_answer_reference={"answer": "revenue"}, marks=2, position=1)
        db.session.add(question)
        db.session.commit()
        question_id = str(question.id)
        assessment_id = str(assessment.id)

    client = app.test_client()
    login = client.post("/api/v1/auth/login", json={"email": "academy-learner@example.com", "password": "A-long-safe-passphrase"})
    assert login.status_code == 200

    started = client.post(f"/api/v1/academy/assessments/{assessment_id}/attempts")
    assert started.status_code == 201
    assert "correct_answer_reference" not in started.get_json()["questions"][0]
    attempt_id = started.get_json()["attempt"]["id"]

    submitted = client.post(f"/api/v1/academy/assessment-attempts/{attempt_id}/submit",
                            json={"answers": {question_id: "revenue"}})
    assert submitted.status_code == 200
    assert submitted.get_json()["attempt"]["status"] == "passed"
    assert submitted.get_json()["attempt"]["score_percent"] == 100

    duplicate = client.post(f"/api/v1/academy/assessment-attempts/{attempt_id}/submit",
                            json={"answers": {question_id: "revenue"}})
    assert duplicate.status_code == 409
