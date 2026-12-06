"""Incubator authentication and project-scoped authorization helpers."""

from functools import wraps
import uuid

from flask import jsonify

from ..auth.session_service import get_current_session
from ..extensions import db
from .models import IncubationProject, IncubationProjectMember

EDIT_ROLES = {"owner", "founder", "cofounder", "project_lead", "business_analyst", "finance_contributor", "marketing_contributor", "technical_contributor", "research_contributor"}
ALLOWED_ROLES = EDIT_ROLES | {"viewer"}


def valid_session_required(view):
    """Require both a browser session and its non-revoked database record."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        current = get_current_session()
        if current is None:
            return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401
        return view(*args, **kwargs)
    return wrapped


def get_project(project_id, user_id, edit=False):
    """Return an authorized project and role, or None without leaking existence."""
    try:
        project_uuid = uuid.UUID(str(project_id))
    except (TypeError, ValueError):
        return None, None
    project = db.session.get(IncubationProject, project_uuid)
    if project is None or project.status == "deleted":
        return None, None
    if project.owner_user_id == user_id:
        return project, "owner"
    member = db.session.query(IncubationProjectMember).filter_by(project_id=project.id, user_id=user_id).first()
    if not member or (edit and member.role not in EDIT_ROLES):
        return None, None
    return project, member.role


def project_or_error(project_id, edit=False):
    """Resolve the current user's project access with a non-enumerable 404."""
    current = get_current_session()
    if current is None:
        return None, None, None, (jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401)
    project, role = get_project(project_id, current.user_id, edit=edit)
    if project is None:
        return current, None, None, (jsonify(error={"code": "NOT_FOUND", "message": "Project not found"}), 404)
    return current, project, role, None


def project_access(project_id, edit=False):
    """Flask decorator enforcing owner/member access to a project endpoint."""
    def decorate(view):
        @wraps(view)
        @valid_session_required
        def wrapped(*args, **kwargs):
            current = get_current_session()
            project, role = get_project(project_id, current.user_id, edit=edit)
            if project is None:
                return jsonify(error={"code": "NOT_FOUND", "message": "Project not found"}), 404
            return view(*args, **kwargs, _project=project, _role=role, _current=current)
        return wrapped
    return decorate
