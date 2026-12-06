"""Incubation programmes, applications and human-reviewed decisions."""

from datetime import datetime, timezone

from flask import jsonify

from ...extensions import db
from ...models.security import PlatformRole, UserPlatformRole
from ..models import IncubationApplication, IncubationProgramme, IncubationProject
from ..policies import valid_session_required
from . import incubator_blueprint
from .common import body_or_error, bounded_text, valid_uuid
from ...auth.session_service import get_current_session

ADMIN_ROLES = {"platform_admin", "platform_super_admin"}
APPLICATION_STATUSES = {"draft", "submitted", "under_review", "shortlisted", "accepted", "rejected", "waitlisted", "withdrawn"}


def _admin(user_id):
    return bool(db.session.query(UserPlatformRole).join(PlatformRole, UserPlatformRole.role_id == PlatformRole.id)
                .filter(UserPlatformRole.user_id == user_id, PlatformRole.code.in_(ADMIN_ROLES)).first())


def _programme(row):
    return {"id": str(row.id), "name": row.name, "description": row.description,
            "organizer": row.organizer, "location": row.location, "eligibility": row.eligibility,
            "target_audience": row.target_audience, "industry": row.industry, "objectives": row.objectives or [],
            "status": row.status,
            "application_open_at": row.application_open_at.isoformat() if row.application_open_at else None,
            "application_close_at": row.application_close_at.isoformat() if row.application_close_at else None,
            "starts_at": row.starts_at.isoformat() if row.starts_at else None,
            "ends_at": row.ends_at.isoformat() if row.ends_at else None}


def _application(row):
    return {"id": str(row.id), "programme_id": str(row.programme_id), "project_id": str(row.project_id),
            "responses": row.responses, "status": row.status, "review_notes": row.review_notes,
            "created_at": row.created_at.isoformat(), "updated_at": row.updated_at.isoformat()}


def _parse_date(value, field):
    if value in (None, ""):
        return None, None
    if not isinstance(value, str):
        return None, f"{field} must be an ISO-8601 datetime"
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed, None
    except ValueError:
        return None, f"{field} must be an ISO-8601 datetime"


@incubator_blueprint.get("/incubator/programmes")
@valid_session_required
def list_programmes():
    current = get_current_session()
    query = db.session.query(IncubationProgramme)
    if not _admin(current.user_id):
        query = query.filter(IncubationProgramme.status.in_(["published", "applications_open", "applications_closed", "active", "completed"]))
    rows = query.order_by(IncubationProgramme.created_at.desc()).limit(100).all()
    return jsonify(programmes=[_programme(row) for row in rows])


@incubator_blueprint.post("/incubator/programmes")
@valid_session_required
def create_programme():
    current = get_current_session()
    if not _admin(current.user_id):
        return jsonify(error={"code": "FORBIDDEN", "message": "Programme administration permission is required"}), 403
    body, error = body_or_error()
    if error:
        return error
    name, issue = bounded_text(body.get("name"), "name", 180, required=True)
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    row = IncubationProgramme(name=name, description=body.get("description"), organizer=body.get("organizer"),
                              location=body.get("location"), eligibility=body.get("eligibility"),
                              target_audience=body.get("target_audience"), industry=body.get("industry"),
                              objectives=body.get("objectives", []), required_documents=body.get("required_documents", []),
                              created_by_user_id=current.user_id, status="draft")
    for key in ("application_open_at", "application_close_at", "starts_at", "ends_at"):
        value, issue = _parse_date(body.get(key), key)
        if issue:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
        setattr(row, key, value)
    db.session.add(row)
    db.session.commit()
    return jsonify(programme=_programme(row)), 201


@incubator_blueprint.patch("/incubator/programmes/<programme_id>")
@valid_session_required
def update_programme(programme_id):
    current = get_current_session()
    programme_uuid = valid_uuid(programme_id)
    row = db.session.get(IncubationProgramme, programme_uuid) if programme_uuid else None
    if not row:
        return jsonify(error={"code": "NOT_FOUND", "message": "Programme not found"}), 404
    if not _admin(current.user_id) and row.created_by_user_id != current.user_id:
        return jsonify(error={"code": "NOT_FOUND", "message": "Programme not found"}), 404
    body, error = body_or_error()
    if error:
        return error
    scalar_fields = {"name": 180, "description": 8000, "organizer": 180, "location": 180, "eligibility": 4000, "target_audience": 180, "industry": 100}
    for field, max_len in scalar_fields.items():
        if field in body:
            value, issue = bounded_text(body[field], field, max_len, required=field == "name")
            if issue:
                return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
            setattr(row, field, value)
    if "status" in body:
        allowed_status = {"draft", "published", "applications_open", "applications_closed", "active", "completed", "archived"}
        if body["status"] not in allowed_status:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Programme status is invalid"}), 400
        row.status = body["status"]
    for key in ("application_open_at", "application_close_at", "starts_at", "ends_at"):
        if key in body:
            value, issue = _parse_date(body[key], key)
            if issue:
                return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
            setattr(row, key, value)
    if "objectives" in body:
        if not isinstance(body["objectives"], list) or len(body["objectives"]) > 30:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Objectives must be a list of at most 30 items"}), 400
        row.objectives = body["objectives"]
    db.session.commit()
    return jsonify(programme=_programme(row))


@incubator_blueprint.get("/incubator/programmes/<programme_id>")
@valid_session_required
def get_programme(programme_id):
    current = get_current_session()
    programme_uuid = valid_uuid(programme_id)
    row = db.session.get(IncubationProgramme, programme_uuid) if programme_uuid else None
    if not row or (row.status in {"draft", "archived"} and not _admin(current.user_id) and row.created_by_user_id != current.user_id):
        return jsonify(error={"code": "NOT_FOUND", "message": "Programme not found"}), 404
    return jsonify(programme=_programme(row), notice="Programme listing does not imply affiliation with external institutions.")


@incubator_blueprint.post("/incubator/programmes/<programme_id>/applications")
@valid_session_required
def submit_application(programme_id):
    current = get_current_session()
    programme_uuid = valid_uuid(programme_id)
    programme = db.session.get(IncubationProgramme, programme_uuid) if programme_uuid else None
    now = datetime.now(timezone.utc)
    if not programme or programme.status not in {"applications_open", "published"}:
        return jsonify(error={"code": "NOT_FOUND", "message": "Applications are not available"}), 404
    if programme.application_open_at and now < programme.application_open_at:
        return jsonify(error={"code": "APPLICATIONS_NOT_OPEN", "message": "Applications have not opened"}), 409
    if programme.application_close_at and now > programme.application_close_at:
        return jsonify(error={"code": "APPLICATIONS_CLOSED", "message": "The application period has ended"}), 409
    body, error = body_or_error()
    if error:
        return error
    project_uuid = valid_uuid(body.get("project_id"))
    project = db.session.get(IncubationProject, project_uuid) if project_uuid else None
    if not project or project.owner_user_id != current.user_id:
        return jsonify(error={"code": "NOT_FOUND", "message": "Project not found"}), 404
    responses = body.get("responses", {})
    if not isinstance(responses, dict) or len(str(responses)) > 20000:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Application responses must be a JSON object no larger than 20KB"}), 400
    is_draft = body.get("draft", False) is True
    application = db.session.query(IncubationApplication).filter_by(programme_id=programme.id,
                        applicant_user_id=current.user_id, project_id=project.id).first()
    if application and application.status not in {"draft", "submitted"}:
        return jsonify(error={"code": "CONFLICT", "message": "This application is already under review"}), 409
    if not application:
        application = IncubationApplication(programme_id=programme.id, project_id=project.id,
                                            applicant_user_id=current.user_id, responses=responses,
                                            status="draft" if is_draft else "submitted")
        db.session.add(application)
    else:
        application.responses = responses
        application.status = "draft" if is_draft else "submitted"
    db.session.commit()
    return jsonify(application=_application(application)), 201 if application.status == "submitted" else 200


@incubator_blueprint.get("/incubator/applications")
@valid_session_required
def list_applications():
    current = get_current_session()
    rows = db.session.query(IncubationApplication).filter_by(applicant_user_id=current.user_id).order_by(IncubationApplication.updated_at.desc()).all()
    return jsonify(applications=[_application(row) for row in rows])


@incubator_blueprint.get("/incubator/applications/<application_id>")
@valid_session_required
def get_application(application_id):
    current = get_current_session()
    aid = valid_uuid(application_id)
    row = db.session.get(IncubationApplication, aid) if aid else None
    if not row:
        return jsonify(error={"code": "NOT_FOUND", "message": "Application not found"}), 404
    programme = db.session.get(IncubationProgramme, row.programme_id)
    if row.applicant_user_id != current.user_id and not _admin(current.user_id) and (not programme or programme.created_by_user_id != current.user_id):
        return jsonify(error={"code": "NOT_FOUND", "message": "Application not found"}), 404
    return jsonify(application=_application(row))


@incubator_blueprint.post("/incubator/applications/<application_id>/review")
@valid_session_required
def review_application(application_id):
    current = get_current_session()
    aid = valid_uuid(application_id)
    row = db.session.get(IncubationApplication, aid) if aid else None
    if not row:
        return jsonify(error={"code": "NOT_FOUND", "message": "Application not found"}), 404
    programme = db.session.get(IncubationProgramme, row.programme_id)
    if not _admin(current.user_id) and (not programme or programme.created_by_user_id != current.user_id):
        return jsonify(error={"code": "NOT_FOUND", "message": "Application not found"}), 404
    body, error = body_or_error()
    if error:
        return error
    status = body.get("status")
    notes, issue = bounded_text(body.get("review_notes", ""), "review_notes", 8000)
    if issue or status not in {"under_review", "shortlisted", "accepted", "rejected", "waitlisted"}:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or "A valid human review decision is required"}), 400
    row.status = status
    row.review_notes = notes
    row.reviewed_by_user_id = current.user_id
    db.session.commit()
    return jsonify(application=_application(row), decision_by="authorized_human")
