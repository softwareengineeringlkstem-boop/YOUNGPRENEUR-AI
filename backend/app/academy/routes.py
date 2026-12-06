"""Phase 7 Academy API routes."""

import uuid
from datetime import datetime, timezone
from decimal import Decimal

from flask import Blueprint, jsonify, request

from ..auth.decorators import login_required
from ..auth.session_service import get_current_session
from ..extensions import db
from .models import AcademyCategory, AcademyCourse, AcademyCourseModule, AcademyLesson, AcademyEnrollment, AcademyLessonProgress
from .learning import AcademyLearningPath, AcademyLearningPathCourse, AcademyLearningPathEnrollment
from .assessments import AcademyAssessment, AcademyAssessmentAttempt, AcademyQuestion
from .assessment_service import score_objective_answers


academy_blueprint = Blueprint("academy", __name__)


@academy_blueprint.get("/academy/dashboard")
@login_required
def dashboard():
    current = get_current_session()
    enrolled = db.session.query(AcademyEnrollment).filter_by(user_id=current.user_id).count()
    in_progress = db.session.query(AcademyLessonProgress).filter_by(user_id=current.user_id, status="in_progress").count()
    completed = db.session.query(AcademyLessonProgress).filter_by(user_id=current.user_id, status="completed").count()
    return jsonify(enrolled_courses=enrolled, lessons_in_progress=in_progress,
                   lessons_completed=completed, assessments_pending=0,
                   achievements=0, certificates=0)


@academy_blueprint.get("/academy/categories")
def categories():
    rows = db.session.query(AcademyCategory).filter_by(status="active").order_by(AcademyCategory.name).all()
    return jsonify(categories=[{"id": str(row.id), "name": row.name, "slug": row.slug,
                                "description": row.description} for row in rows])


@academy_blueprint.get("/academy/courses")
def courses():
    category = request.args.get("category")
    query = db.session.query(AcademyCourse).filter(AcademyCourse.status == "published",
                                                   AcademyCourse.visibility == "public")
    if category:
        query = query.join(AcademyCategory).filter(AcademyCategory.slug == category)
    rows = query.order_by(AcademyCourse.title).limit(100).all()
    return jsonify(courses=[{"id": str(row.id), "title": row.title, "slug": row.slug,
                             "short_description": row.short_description,
                             "difficulty": row.difficulty, "language": row.language,
                             "estimated_duration_minutes": row.estimated_duration_minutes,
                             "learning_objectives": row.learning_objectives or []} for row in rows])


@academy_blueprint.get("/academy/learning-paths")
def learning_paths():
    paths = db.session.query(AcademyLearningPath).filter_by(status="published").order_by(AcademyLearningPath.title).all()
    payload = []
    for path in paths:
        links = db.session.query(AcademyLearningPathCourse).filter_by(learning_path_id=path.id).order_by(AcademyLearningPathCourse.position).all()
        course_rows = [db.session.get(AcademyCourse, link.course_id) for link in links]
        payload.append({
            "id": str(path.id),
            "title": path.title,
            "description": path.description,
            "difficulty": path.difficulty,
            "estimated_duration_minutes": path.estimated_duration_minutes,
            "courses": [{"id": str(course.id), "title": course.title, "required": link.required}
                        for link, course in zip(links, course_rows) if course and course.status == "published" and course.visibility == "public"],
        })
    return jsonify(learning_paths=payload)


@academy_blueprint.post("/academy/learning-paths/<path_id>/enroll")
@login_required
def enroll_learning_path(path_id):
    current = get_current_session()
    try:
        path_uuid = uuid.UUID(path_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Learning path not found"}), 404
    path = db.session.query(AcademyLearningPath).filter_by(id=path_uuid, status="published").first()
    if not path:
        return jsonify(error={"code": "NOT_FOUND", "message": "Learning path not found"}), 404
    enrollment = db.session.query(AcademyLearningPathEnrollment).filter_by(user_id=current.user_id, learning_path_id=path.id).first()
    if not enrollment:
        enrollment = AcademyLearningPathEnrollment(user_id=current.user_id, learning_path_id=path.id)
        db.session.add(enrollment)
        db.session.flush()
    links = db.session.query(AcademyLearningPathCourse).filter_by(learning_path_id=path.id, required=True).all()
    for link in links:
        course = db.session.get(AcademyCourse, link.course_id)
        if not course or course.status != "published" or course.visibility != "public":
            continue
        existing = db.session.query(AcademyEnrollment).filter_by(user_id=current.user_id, course_id=course.id).first()
        if not existing:
            db.session.add(AcademyEnrollment(user_id=current.user_id, course_id=course.id, enrollment_source="learning_path", status="active"))
    db.session.commit()
    return jsonify(status="ok", enrollment={"id": str(enrollment.id), "status": enrollment.status}), 201


@academy_blueprint.get("/academy/courses/<course_id>")
def course_details(course_id):
    try:
        cid = uuid.UUID(course_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Course not found"}), 404
    course = db.session.get(AcademyCourse, cid)
    if not course or course.status != "published" or course.visibility != "public":
        return jsonify(error={"code": "NOT_FOUND", "message": "Course not found"}), 404
    modules = db.session.query(AcademyCourseModule).filter_by(course_id=course.id, status="published").order_by(AcademyCourseModule.position).all()
    module_payload = []
    for module in modules:
        lessons = db.session.query(AcademyLesson).filter_by(module_id=module.id, status="published").order_by(AcademyLesson.position).all()
        module_payload.append({
            "id": str(module.id),
            "title": module.title,
            "position": module.position,
            "learning_objectives": module.learning_objectives or [],
            "lessons": [{
                "id": str(lesson.id),
                "title": lesson.title,
                "lesson_type": lesson.lesson_type,
                "estimated_duration_minutes": lesson.estimated_duration_minutes,
                "position": lesson.position,
            } for lesson in lessons],
        })
    return jsonify(course={"id": str(course.id), "title": course.title, "slug": course.slug,
                           "description": course.description, "difficulty": course.difficulty,
                           "estimated_duration_minutes": course.estimated_duration_minutes,
                           "learning_objectives": course.learning_objectives or []},
                   modules=module_payload)


@academy_blueprint.post("/academy/courses/<course_id>/enroll")
@login_required
def enroll(course_id):
    current = get_current_session()
    try:
        cid = uuid.UUID(course_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Course not found"}), 404
    course = db.session.get(AcademyCourse, cid)
    if not course or course.status != "published" or course.visibility != "public":
        return jsonify(error={"code": "NOT_FOUND", "message": "Course not found"}), 404
    existing = db.session.query(AcademyEnrollment).filter_by(user_id=current.user_id, course_id=course.id).first()
    if existing:
        return jsonify(status="ok", enrollment={"id": str(existing.id), "status": existing.status})
    enrollment = AcademyEnrollment(user_id=current.user_id, course_id=course.id,
                                   enrollment_source="self", status="active")
    db.session.add(enrollment)
    db.session.commit()
    return jsonify(status="ok", enrollment={"id": str(enrollment.id), "status": enrollment.status}), 201


@academy_blueprint.post("/academy/lessons/<lesson_id>/start")
@login_required
def start_lesson(lesson_id):
    current = get_current_session()
    try:
        lid = uuid.UUID(lesson_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Lesson not found"}), 404
    lesson = db.session.get(AcademyLesson, lid)
    if not lesson or lesson.status != "published":
        return jsonify(error={"code": "NOT_FOUND", "message": "Lesson not found"}), 404
    module = db.session.get(AcademyCourseModule, lesson.module_id)
    course = db.session.get(AcademyCourse, module.course_id) if module else None
    if not module or module.status != "published" or not course or course.status != "published" or course.visibility != "public":
        return jsonify(error={"code": "NOT_FOUND", "message": "Lesson not found"}), 404
    enrollment = db.session.query(AcademyEnrollment).filter_by(user_id=current.user_id, course_id=module.course_id, status="active").first()
    if not enrollment:
        return jsonify(error={"code": "FORBIDDEN", "message": "Enroll in the course before starting this lesson"}), 403
    progress = db.session.query(AcademyLessonProgress).filter_by(user_id=current.user_id, lesson_id=lesson.id).first()
    if not progress:
        progress = AcademyLessonProgress(user_id=current.user_id, course_id=module.course_id,
                                         lesson_id=lesson.id, status="in_progress")
        db.session.add(progress)
    progress.last_accessed_at = progress.last_accessed_at or __import__('datetime').datetime.now(__import__('datetime').timezone.utc)
    db.session.commit()
    return jsonify(status="ok", lesson={"id": str(lesson.id), "title": lesson.title,
                                        "content": lesson.content,
                                        "estimated_duration_minutes": lesson.estimated_duration_minutes})


@academy_blueprint.post("/academy/lessons/<lesson_id>/complete")
@login_required
def complete_lesson(lesson_id):
    current = get_current_session()
    try:
        lid = uuid.UUID(lesson_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Lesson not found"}), 404
    progress = db.session.query(AcademyLessonProgress).filter_by(user_id=current.user_id, lesson_id=lid).first()
    if not progress:
        return jsonify(error={"code": "NOT_FOUND", "message": "Lesson progress not found"}), 404
    progress.status = "completed"
    progress.completed_at = __import__('datetime').datetime.now(__import__('datetime').timezone.utc)
    db.session.commit()
    return jsonify(status="ok", lesson_progress={"status": progress.status, "completed_at": progress.completed_at.isoformat()})


@academy_blueprint.get("/academy/courses/<course_id>/assessments")
@login_required
def list_assessments(course_id):
    current = get_current_session()
    try:
        cid = uuid.UUID(course_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Course not found"}), 404
    course = db.session.get(AcademyCourse, cid)
    enrollment = db.session.query(AcademyEnrollment).filter_by(user_id=current.user_id, course_id=cid, status="active").first()
    if not course or course.status != "published" or course.visibility != "public" or not enrollment:
        return jsonify(error={"code": "NOT_FOUND", "message": "Course not found"}), 404
    rows = db.session.query(AcademyAssessment).filter_by(course_id=cid, status="published").order_by(AcademyAssessment.created_at).all()
    return jsonify(assessments=[{"id": str(row.id), "title": row.title, "description": row.description,
                                 "assessment_type": row.assessment_type, "time_limit_minutes": row.time_limit_minutes,
                                 "pass_mark": float(row.pass_mark), "max_attempts": row.max_attempts}
                                for row in rows])


@academy_blueprint.post("/academy/assessments/<assessment_id>/attempts")
@login_required
def start_assessment_attempt(assessment_id):
    current = get_current_session()
    try:
        aid = uuid.UUID(assessment_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Assessment not found"}), 404
    assessment = db.session.get(AcademyAssessment, aid)
    course = db.session.get(AcademyCourse, assessment.course_id) if assessment else None
    enrolled = course and db.session.query(AcademyEnrollment).filter_by(user_id=current.user_id, course_id=course.id, status="active").first()
    if not assessment or assessment.status != "published" or not course or course.status != "published" or course.visibility != "public" or not enrolled:
        return jsonify(error={"code": "NOT_FOUND", "message": "Assessment not found"}), 404
    prior_count = db.session.query(AcademyAssessmentAttempt).filter_by(assessment_id=aid, user_id=current.user_id).count()
    if assessment.max_attempts is not None and prior_count >= assessment.max_attempts:
        return jsonify(error={"code": "ATTEMPTS_EXHAUSTED", "message": "No attempts remain"}), 409
    attempt = AcademyAssessmentAttempt(assessment_id=aid, user_id=current.user_id)
    db.session.add(attempt)
    db.session.commit()
    questions = db.session.query(AcademyQuestion).filter_by(assessment_id=aid).order_by(AcademyQuestion.position).all()
    return jsonify(attempt={"id": str(attempt.id), "status": attempt.status},
                   questions=[{"id": str(question.id), "question_type": question.question_type,
                               "question_text": question.question_text, "options": question.options,
                               "marks": float(question.marks), "position": question.position}
                              for question in questions]), 201


@academy_blueprint.post("/academy/assessment-attempts/<attempt_id>/submit")
@login_required
def submit_assessment_attempt(attempt_id):
    current = get_current_session()
    try:
        attempt_uuid = uuid.UUID(attempt_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Assessment attempt not found"}), 404
    attempt = db.session.query(AcademyAssessmentAttempt).filter_by(id=attempt_uuid, user_id=current.user_id).first()
    if not attempt:
        return jsonify(error={"code": "NOT_FOUND", "message": "Assessment attempt not found"}), 404
    if attempt.status != "in_progress":
        return jsonify(error={"code": "CONFLICT", "message": "Assessment attempt has already been submitted"}), 409
    answers = (request.get_json(silent=True) or {}).get("answers", {})
    if not isinstance(answers, dict) or len(answers) > 200:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Answers must be an object with at most 200 entries"}), 400
    questions = db.session.query(AcademyQuestion).filter_by(assessment_id=attempt.assessment_id).order_by(AcademyQuestion.position).all()
    if any(question.question_type not in {"multiple_choice", "single_choice", "true_false"} for question in questions):
        return jsonify(error={"code": "UNSUPPORTED_ASSESSMENT", "message": "This assessment requires manual review and cannot be auto-scored"}), 409
    awarded, total = score_objective_answers(questions, answers)
    percent = (awarded / total * Decimal("100")) if total else Decimal("0")
    assessment = db.session.get(AcademyAssessment, attempt.assessment_id)
    attempt.score = percent.quantize(Decimal("0.01"))
    attempt.total_marks = total
    attempt.status = "passed" if percent >= Decimal(str(assessment.pass_mark)) else "failed"
    attempt.submitted_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify(attempt={"id": str(attempt.id), "status": attempt.status,
                            "score_percent": float(attempt.score), "marks_awarded": float(awarded),
                            "total_marks": float(total), "submitted_at": attempt.submitted_at.isoformat()})
