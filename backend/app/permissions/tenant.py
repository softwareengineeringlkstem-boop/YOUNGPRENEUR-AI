"""Roles and permissions inside organizations and businesses.

Platform-wide roles live in registry.py. This module covers the roles a user holds
*inside* one organization or one business, and the central guard that protects
create/edit routes written before roles existed.
"""

import uuid

from flask import jsonify, request

from ..auth.session_service import get_current_session
from ..businesses.models import Business, BusinessMembership
from ..extensions import db
from ..organizations.models import Organization, OrganizationMembership


# Higher number = more authority.
ROLES = {
    "organization": {"organization_owner": 3, "organization_admin": 2, "organization_member": 1},
    "business": {"business_owner": 5, "business_admin": 4, "business_manager": 3,
                 "business_employee": 2, "business_viewer": 1},
}
OWNER_ROLE = {"organization": "organization_owner", "business": "business_owner"}
DEFAULT_ROLE = {"organization": "organization_member", "business": "business_employee"}

_ALL_ORG = set(ROLES["organization"])
_ALL_BIZ = set(ROLES["business"])
_ORG_ADMINS = {"organization_owner", "organization_admin"}
_BIZ_ADMINS = {"business_owner", "business_admin"}

PERMISSIONS = {
    "organization": {
        "organization.read": _ALL_ORG,
        "organization.update": _ORG_ADMINS,
        "settings.read": _ORG_ADMINS,
        "settings.manage": _ORG_ADMINS,
        "member.read": _ORG_ADMINS,
        "member.invite": _ORG_ADMINS,
        "member.manage": _ORG_ADMINS,
        "business.create": _ORG_ADMINS,
    },
    "business": {
        "business.read": _ALL_BIZ,
        "business.update": _BIZ_ADMINS,
        "settings.read": _BIZ_ADMINS | {"business_manager"},
        "settings.manage": _BIZ_ADMINS,
        "member.read": _BIZ_ADMINS | {"business_manager"},
        "member.invite": _BIZ_ADMINS,
        "member.manage": _BIZ_ADMINS,
        "structure.manage": _BIZ_ADMINS,
        "ownership.manage": {"business_owner"},
    },
}

# Routes that existed before roles. The guard below enforces these centrally so
# the route files themselves did not need to change.
GUARDED_ENDPOINTS = {
    "businesses.create_business": ("organization", "business.create"),
    "departments.create_department": ("business", "structure.manage"),
    "branches.create_branch": ("business", "structure.manage"),
    "teams.create_team": ("business", "structure.manage"),
    "ownership.propose_shareholder": ("business", "ownership.manage"),
}


def error(status, code, message):
    return jsonify(error={"code": code, "message": message}), status


def role_allows(scope, role, permission):
    return role in PERMISSIONS[scope].get(permission, set())


def rank(scope, role):
    return ROLES[scope].get(role, 0)


def can_grant(scope, actor_role, new_role):
    """May someone holding actor_role hand out new_role?"""
    if actor_role == OWNER_ROLE[scope]:
        return True
    return rank(scope, new_role) < rank(scope, actor_role)


def can_manage_member(scope, actor_role, target_role, new_role=None):
    """May the actor change or remove a member who currently holds target_role?"""
    if actor_role == OWNER_ROLE[scope]:
        return True
    if rank(scope, actor_role) <= rank(scope, target_role):
        return False
    return new_role is None or rank(scope, new_role) < rank(scope, actor_role)


def membership_for(scope, user_id, scope_id):
    """Return the user's active membership in the organization/business, or None."""
    try:
        sid = uuid.UUID(str(scope_id))
    except (TypeError, ValueError):
        return None
    if scope == "organization":
        return db.session.query(OrganizationMembership).filter_by(
            organization_id=sid, user_id=user_id, membership_status="active").first()
    return db.session.query(BusinessMembership).filter_by(
        business_id=sid, user_id=user_id, membership_status="active").first()


def authorize(scope, scope_id, permission):
    """Check login, membership and permission.

    Returns (current_session, membership, entity, error_response). Non-members get
    404 (so tenants cannot probe each other); members without permission get 403.
    """
    current = get_current_session()
    if current is None:
        return None, None, None, error(401, "UNAUTHENTICATED", "Authentication is required")
    noun = "Organization" if scope == "organization" else "Business"
    membership = membership_for(scope, current.user_id, scope_id)
    if membership is None:
        return current, None, None, error(404, "NOT_FOUND", f"{noun} not found")
    model = Organization if scope == "organization" else Business
    entity = db.session.get(model, uuid.UUID(str(scope_id)))
    if entity is None or entity.deleted_at is not None:
        return current, None, None, error(404, "NOT_FOUND", f"{noun} not found")
    if not role_allows(scope, membership.role_code, permission):
        return current, membership, entity, error(403, "FORBIDDEN", "You do not have permission to do this")
    return current, membership, entity, None


def init_tenant_guard(app):
    """Apply role checks to the older create routes before their views run."""

    @app.before_request
    def enforce_tenant_permissions():
        rule = GUARDED_ENDPOINTS.get(request.endpoint)
        if rule is None:
            return None
        scope, permission = rule
        view_args = request.view_args or {}
        scope_id = view_args.get("organization_id" if scope == "organization" else "business_id")
        current = get_current_session()
        if current is None:
            return None  # the view's own login check answers 401
        membership = membership_for(scope, current.user_id, scope_id)
        if membership is None:
            return None  # the view's own check answers 404
        if not role_allows(scope, membership.role_code, permission):
            return error(403, "FORBIDDEN", "You do not have permission to do this")
        return None