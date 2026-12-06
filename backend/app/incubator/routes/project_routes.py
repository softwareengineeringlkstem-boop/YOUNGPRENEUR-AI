"""Incubator dashboard, project and business idea APIs."""

from datetime import datetime, timezone

from flask import jsonify, request
from sqlalchemy import or_

from ...auth.session_service import get_current_session
from ...extensions import db
from ...models import User
from ..models import (IncubationActivity, IncubationIdea, IncubationProject,
                      IncubationProjectInvitation, IncubationProjectMember, IncubationTask)
from ..policies import ALLOWED_ROLES, EDIT_ROLES, get_project, valid_session_required
from . import incubator_blueprint
from .common import (IDEA_FIELDS, authorized_project, body_or_error, bounded_text,
                     log_activity, serialize_idea, serialize_project, valid_uuid)


@incubator_blueprint.get("/incubator/dashboard")
@valid_session_required
def dashboard():
    current = get_current_session()
    accessible = db.session.query(IncubationProject.id).outerjoin(
        IncubationProjectMember, IncubationProjectMember.project_id == IncubationProject.id
    ).filter(or_(IncubationProject.owner_user_id == current.user_id,
                 IncubationProjectMember.user_id == current.user_id)).subquery()
    project_ids = db.session.query(accessible.c.id)
    projects = db.session.query(IncubationProject).filter(IncubationProject.id.in_(project_ids), IncubationProject.status != "archived").all()
    idea_count = db.session.query(IncubationIdea).filter_by(owner_user_id=current.user_id).count()
    task_count = db.session.query(IncubationTask).filter(IncubationTask.project_id.in_(project_ids), IncubationTask.status.notin_(["completed", "cancelled"])).count()
    completed_tasks = db.session.query(IncubationTask).filter(IncubationTask.project_id.in_(project_ids), IncubationTask.status == "completed").count()
    activity = db.session.query(IncubationActivity).filter(IncubationActivity.project_id.in_(project_ids)).order_by(IncubationActivity.created_at.desc()).limit(8).all()
    stages = {}
    for project in projects:
        stages[project.current_stage] = stages.get(project.current_stage, 0) + 1
    return jsonify(summary={"active_projects": sum(project.status == "active" for project in projects),
                            "ideas_submitted": idea_count,
                            "ideas_being_validated": sum(project.current_stage in {"customer_discovery", "market_research", "validation"} for project in projects),
                            "active_business_plans": db.session.query(IncubationProject).filter(IncubationProject.id.in_(project_ids), IncubationProject.current_stage == "business_planning", IncubationProject.status == "active").count(),
                            "mvp_projects": sum(project.current_stage == "mvp_planning" for project in projects),
                            "completed_milestones": completed_tasks,
                            "pending_tasks": task_count,
                            "stage_distribution": stages},
                   projects=[serialize_project(project) for project in projects[:8]],
                   recent_activity=[{"id": str(row.id), "project_id": str(row.project_id), "action": row.action,
                                     "details": row.details or {}, "created_at": row.created_at.isoformat()} for row in activity],
                   recommendations=[{"type": "next_step", "text": "Choose one assumption to test with a small, low-cost customer discovery activity."}] if projects else [])


@incubator_blueprint.get("/incubator/projects")
@valid_session_required
def list_projects():
    current = get_current_session()
    page = max(1, request.args.get("page", 1, type=int) or 1)
    per_page = min(50, max(1, request.args.get("per_page", 20, type=int) or 20))
    query = db.session.query(IncubationProject).outerjoin(
        IncubationProjectMember, IncubationProjectMember.project_id == IncubationProject.id
    ).filter(or_(IncubationProject.owner_user_id == current.user_id,
                 IncubationProjectMember.user_id == current.user_id)).distinct()
    if request.args.get("status"):
        query = query.filter(IncubationProject.status == request.args["status"])
    total = query.count()
    rows = query.order_by(IncubationProject.updated_at.desc()).offset((page - 1) * per_page).limit(per_page).all()
    return jsonify(projects=[serialize_project(row, get_project(row.id, current.user_id)[1]) for row in rows],
                   pagination={"page": page, "per_page": per_page, "total": total, "pages": (total + per_page - 1) // per_page})


@incubator_blueprint.post("/incubator/projects")
@valid_session_required
def create_project():
    current = get_current_session()
    body, error = body_or_error()
    if error:
        return error
    title, issue = bounded_text(body.get("title"), "title", 180, required=True)
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    idea = None
    if body.get("idea_id"):
        idea_uuid = valid_uuid(body["idea_id"])
        idea = db.session.get(IncubationIdea, idea_uuid) if idea_uuid else None
        if not idea or idea.owner_user_id != current.user_id:
            return jsonify(error={"code": "NOT_FOUND", "message": "Idea not found"}), 404
    project = IncubationProject(owner_user_id=current.user_id, created_by_user_id=current.user_id,
                                idea_id=idea.id if idea else None,
                                title=title or idea.title,
                                description=body.get("description", idea.detailed_description if idea else None),
                                industry=body.get("industry", idea.industry if idea else None),
                                target_location=body.get("target_location", idea.target_location if idea else None),
                                visibility="private")
    db.session.add(project)
    db.session.flush()
    log_activity(project.id, current.user_id, "project_created", {"title": project.title})
    if idea:
        idea.status = "converted"
    db.session.commit()
    return jsonify(project=serialize_project(project, "owner")), 201


@incubator_blueprint.get("/incubator/projects/<project_id>")
@valid_session_required
def get_project_details(project_id):
    current, project, role, error = authorized_project(project_id)
    if error:
        return error
    idea = db.session.get(IncubationIdea, project.idea_id) if project.idea_id else None
    recent = db.session.query(IncubationActivity).filter_by(project_id=project.id).order_by(IncubationActivity.created_at.desc()).limit(20).all()
    return jsonify(project=serialize_project(project, role), idea=serialize_idea(idea) if idea else None,
                   activity=[{"action": item.action, "details": item.details or {}, "created_at": item.created_at.isoformat()} for item in recent])


@incubator_blueprint.patch("/incubator/projects/<project_id>")
@valid_session_required
def update_project(project_id):
    current, project, role, error = authorized_project(project_id, edit=True)
    if error:
        return error
    if role != "owner" and role not in EDIT_ROLES:
        return jsonify(error={"code": "FORBIDDEN", "message": "Project owner permission required"}), 403
    body, error = body_or_error()
    if error:
        return error
    for field, max_length in (("title", 180), ("description", 8000), ("industry", 100), ("target_location", 180)):
        if field in body:
            value, issue = bounded_text(body[field], field, max_length, required=field == "title")
            if issue:
                return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
            setattr(project, field, value)
    if "status" in body and body["status"] in {"active", "paused"}:
        project.status = body["status"]
    log_activity(project.id, current.user_id, "project_updated")
    db.session.commit()
    return jsonify(project=serialize_project(project, role))


@incubator_blueprint.post("/incubator/projects/<project_id>/archive")
@valid_session_required
def archive_project(project_id):
    current, project, role, error = authorized_project(project_id, edit=True)
    if error:
        return error
    if role != "owner":
        return jsonify(error={"code": "FORBIDDEN", "message": "Only the project owner may archive it"}), 403
    project.status = "archived"
    log_activity(project.id, current.user_id, "project_archived")
    db.session.commit()
    return jsonify(status="ok", project=serialize_project(project, role))


@incubator_blueprint.post("/incubator/projects/<project_id>/restore")
@valid_session_required
def restore_project(project_id):
    current, project, role, error = authorized_project(project_id)
    if error:
        return error
    if role != "owner":
        return jsonify(error={"code": "FORBIDDEN", "message": "Only the project owner may restore it"}), 403
    project.status = "active"
    log_activity(project.id, current.user_id, "project_restored")
    db.session.commit()
    return jsonify(status="ok", project=serialize_project(project, role))


@incubator_blueprint.delete("/incubator/projects/<project_id>")
@valid_session_required
def delete_project(project_id):
    current, project, role, error = authorized_project(project_id)
    if error:
        return error
    if role != "owner":
        return jsonify(error={"code": "FORBIDDEN", "message": "Only the project owner may request project deletion"}), 403
    project.status = "deleted"
    log_activity(project.id, current.user_id, "project_deletion_requested", {"retained_for": "configured retention policy"})
    db.session.commit()
    return jsonify(status="deleted", message="The project has been soft-deleted; related records remain subject to retention policy.")


@incubator_blueprint.get("/incubator/ideas")
@valid_session_required
def list_ideas():
    current = get_current_session()
    page = max(1, request.args.get("page", 1, type=int) or 1)
    per_page = min(50, max(1, request.args.get("per_page", 20, type=int) or 20))
    query = db.session.query(IncubationIdea).filter(IncubationIdea.owner_user_id == current.user_id, IncubationIdea.status != "deleted")
    total = query.count()
    rows = query.order_by(IncubationIdea.updated_at.desc()).offset((page - 1) * per_page).limit(per_page).all()
    return jsonify(ideas=[serialize_idea(row) for row in rows], pagination={"page": page, "per_page": per_page, "total": total})


@incubator_blueprint.post("/incubator/ideas")
@valid_session_required
def create_idea():
    current = get_current_session()
    body, error = body_or_error()
    if error:
        return error
    title, issue = bounded_text(body.get("title"), "title", IDEA_FIELDS["title"], required=True)
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    idea = IncubationIdea(owner_user_id=current.user_id, title=title)
    for field, max_length in IDEA_FIELDS.items():
        if field == "title" or field not in body:
            continue
        value, issue = bounded_text(body[field], field, max_length)
        if issue:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
        setattr(idea, field, value)
    for field in ("assumptions", "risks", "startup_resources", "objectives"):
        if field in body:
            if not isinstance(body[field], list) or len(body[field]) > 50 or any(not isinstance(item, str) or len(item) > 500 for item in body[field]):
                return jsonify(error={"code": "VALIDATION_ERROR", "message": f"{field} must be a list of up to 50 short text items"}), 400
            setattr(idea, field, body[field])
    db.session.add(idea)
    db.session.commit()
    return jsonify(idea=serialize_idea(idea)), 201


@incubator_blueprint.get("/incubator/ideas/<idea_id>")
@valid_session_required
def get_idea(idea_id):
    current = get_current_session()
    idea_uuid = valid_uuid(idea_id)
    idea = db.session.get(IncubationIdea, idea_uuid) if idea_uuid else None
    if not idea or idea.owner_user_id != current.user_id:
        return jsonify(error={"code": "NOT_FOUND", "message": "Idea not found"}), 404
    return jsonify(idea=serialize_idea(idea))


@incubator_blueprint.patch("/incubator/ideas/<idea_id>")
@valid_session_required
def update_idea(idea_id):
    current = get_current_session()
    idea_uuid = valid_uuid(idea_id)
    idea = db.session.get(IncubationIdea, idea_uuid) if idea_uuid else None
    if not idea or idea.owner_user_id != current.user_id:
        return jsonify(error={"code": "NOT_FOUND", "message": "Idea not found"}), 404
    body, error = body_or_error()
    if error:
        return error
    for field, max_length in IDEA_FIELDS.items():
        if field in body:
            value, issue = bounded_text(body[field], field, max_length, required=field == "title")
            if issue:
                return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
            setattr(idea, field, value)
    for field in ("assumptions", "risks", "startup_resources", "objectives"):
        if field in body:
            if not isinstance(body[field], list) or len(body[field]) > 50 or any(not isinstance(item, str) or len(item) > 500 for item in body[field]):
                return jsonify(error={"code": "VALIDATION_ERROR", "message": f"{field} must be a list of up to 50 short text items"}), 400
            setattr(idea, field, body[field])
    if body.get("status") in {"draft", "active", "archived"}:
        idea.status = body["status"]
    db.session.commit()
    return jsonify(idea=serialize_idea(idea))


@incubator_blueprint.delete("/incubator/ideas/<idea_id>")
@valid_session_required
def delete_idea(idea_id):
    current = get_current_session()
    idea_uuid = valid_uuid(idea_id)
    idea = db.session.get(IncubationIdea, idea_uuid) if idea_uuid else None
    if not idea or idea.owner_user_id != current.user_id:
        return jsonify(error={"code": "NOT_FOUND", "message": "Idea not found"}), 404
    idea.status = "deleted"
    db.session.commit()
    return jsonify(status="deleted", message="The idea was soft-deleted subject to retention policy.")


@incubator_blueprint.post("/incubator/ideas/<idea_id>/duplicate")
@valid_session_required
def duplicate_idea(idea_id):
    current = get_current_session()
    idea_uuid = valid_uuid(idea_id)
    source = db.session.get(IncubationIdea, idea_uuid) if idea_uuid else None
    if not source or source.owner_user_id != current.user_id or source.status == "deleted":
        return jsonify(error={"code": "NOT_FOUND", "message": "Idea not found"}), 404
    duplicate = IncubationIdea(owner_user_id=current.user_id, title=f"{source.title} (copy)"[:180],
        **{field: getattr(source, field) for field in IDEA_FIELDS if field != "title"},
        assumptions=list(source.assumptions or []), risks=list(source.risks or []),
        startup_resources=list(source.startup_resources or []), objectives=list(source.objectives or []), status="draft")
    db.session.add(duplicate)
    db.session.commit()
    return jsonify(idea=serialize_idea(duplicate)), 201


@incubator_blueprint.post("/incubator/ideas/compare")
@valid_session_required
def compare_ideas():
    current = get_current_session()
    body, error = body_or_error()
    if error:
        return error
    ids = body.get("idea_ids")
    if not isinstance(ids, list) or not 2 <= len(ids) <= 5:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Provide between two and five idea IDs"}), 400
    uuids = [valid_uuid(value) for value in ids]
    if any(value is None for value in uuids) or len(set(uuids)) != len(uuids):
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Idea IDs must be unique valid UUIDs"}), 400
    rows = db.session.query(IncubationIdea).filter(IncubationIdea.id.in_(uuids), IncubationIdea.owner_user_id == current.user_id, IncubationIdea.status != "deleted").all()
    if len(rows) != len(uuids):
        return jsonify(error={"code": "NOT_FOUND", "message": "One or more ideas were not found"}), 404
    return jsonify(ideas=[serialize_idea(row) for row in rows])


@incubator_blueprint.post("/incubator/ideas/<idea_id>/convert")
@valid_session_required
def convert_idea(idea_id):
    current = get_current_session()
    idea_uuid = valid_uuid(idea_id)
    idea = db.session.get(IncubationIdea, idea_uuid) if idea_uuid else None
    if not idea or idea.owner_user_id != current.user_id:
        return jsonify(error={"code": "NOT_FOUND", "message": "Idea not found"}), 404
    body, error = body_or_error()
    if error:
        return error
    title = body.get("title", idea.title)
    title, issue = bounded_text(title, "title", 180, required=True)
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    project = IncubationProject(owner_user_id=current.user_id, created_by_user_id=current.user_id,
                                idea_id=idea.id, title=title, description=idea.detailed_description,
                                industry=idea.industry, target_location=idea.target_location)
    db.session.add(project)
    db.session.flush()
    idea.status = "converted"
    log_activity(project.id, current.user_id, "idea_converted", {"idea_id": str(idea.id)})
    db.session.commit()
    return jsonify(project=serialize_project(project, "owner")), 201


@incubator_blueprint.post("/incubator/projects/<project_id>/collaborators")
@valid_session_required
def invite_collaborator(project_id):
    current, project, role, error = authorized_project(project_id, edit=True)
    if error:
        return error
    if role != "owner":
        return jsonify(error={"code": "FORBIDDEN", "message": "Only the project owner may invite collaborators"}), 403
    body, error = body_or_error()
    if error:
        return error
    invitee_id = valid_uuid(body.get("user_id"))
    collaborator_role = body.get("role", "viewer")
    user = db.session.get(User, invitee_id) if invitee_id else None
    if not user or user.id == current.user_id or collaborator_role not in ALLOWED_ROLES - {"owner"}:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "A valid collaborator and project role are required"}), 400
    invitation = IncubationProjectInvitation(project_id=project.id, invitee_user_id=user.id,
                                             invited_by_user_id=current.user_id, role=collaborator_role)
    db.session.add(invitation)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify(error={"code": "CONFLICT", "message": "A pending or prior invitation already exists"}), 409
    return jsonify(invitation={"id": str(invitation.id), "status": invitation.status, "role": invitation.role}), 201


@incubator_blueprint.get("/incubator/invitations")
@valid_session_required
def list_project_invitations():
    current = get_current_session()
    rows = db.session.query(IncubationProjectInvitation).filter_by(invitee_user_id=current.user_id, status="pending").order_by(IncubationProjectInvitation.created_at.desc()).all()
    return jsonify(invitations=[{"id": str(row.id), "project_id": str(row.project_id), "role": row.role, "created_at": row.created_at.isoformat()} for row in rows])


@incubator_blueprint.post("/incubator/invitations/<invitation_id>/respond")
@valid_session_required
def respond_to_invitation(invitation_id):
    current = get_current_session()
    invitation_uuid = valid_uuid(invitation_id)
    invitation = db.session.get(IncubationProjectInvitation, invitation_uuid) if invitation_uuid else None
    if not invitation or invitation.invitee_user_id != current.user_id or invitation.status != "pending":
        return jsonify(error={"code": "NOT_FOUND", "message": "Invitation not found"}), 404
    body, error = body_or_error()
    if error:
        return error
    action = body.get("action")
    if action not in {"accept", "decline"}:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Action must be accept or decline"}), 400
    invitation.status = "accepted" if action == "accept" else "declined"
    invitation.responded_at = datetime.now(timezone.utc)
    if action == "accept":
        db.session.add(IncubationProjectMember(project_id=invitation.project_id, user_id=current.user_id, role=invitation.role))
    db.session.commit()
    return jsonify(status=invitation.status)
