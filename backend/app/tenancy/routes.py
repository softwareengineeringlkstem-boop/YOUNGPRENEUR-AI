"""Members, edit and settings APIs for organizations and businesses (Phase 4)."""

import json
import uuid
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from ..auth.decorators import login_required
from ..businesses.models import Business, BusinessMembership, BusinessSettings
from ..businesses.routes import BUSINESS_STAGES
from ..branches.models import BranchMembership, BusinessBranch
from ..departments.models import BusinessDepartment, DepartmentMembership
from ..extensions import db
from ..invitations.models import BusinessInvitation, OrganizationInvitation
from ..models import AuditLog, User, UserProfile
from ..organizations.models import Organization, OrganizationMembership, OrganizationSettings
from ..permissions.tenant import (
    OWNER_ROLE, ROLES, authorize, can_manage_member, error, role_allows,
)
from ..teams.models import BusinessTeam, TeamMembership


tenancy_blueprint = Blueprint("tenancy", __name__)

MAX_SETTINGS_BYTES = 16384

ORG_EDITABLE = {
    "name": 180, "display_name": 180, "description": 4000, "industry": 120, "country_code": 2,
    "region": 120, "city": 120, "website": 255, "contact_email": 320, "contact_phone": 32,
    "default_currency": 3, "default_timezone": 64, "preferred_language": 16,
}
BUSINESS_EDITABLE = {
    "name": 180, "trading_name": 180, "description": 4000, "business_category": 64, "industry": 120,
    "business_stage": 32, "legal_entity_type": 64, "registration_country": 2, "registration_number": 128,
    "website": 255, "business_email": 320, "business_phone": 32, "country_code": 2, "region": 120,
    "city": 120, "physical_address": 1000, "postal_address": 1000, "default_currency": 3,
    "timezone": 64, "preferred_language": 16,
}
REQUIRED = {"name"}
UPPERCASE = {"country_code", "registration_country", "default_currency"}


def audit(actor_id, target_id, event_type, metadata):
    db.session.add(AuditLog(actor_user_id=actor_id, target_user_id=target_id, event_type=event_type,
                            outcome="success", safe_metadata=metadata))


def parse_uuid(value):
    try:
        return uuid.UUID(str(value))
    except (TypeError, ValueError):
        return None


def clean_fields(data, allowed):
    """Return (values, error_response). Only allow-listed text fields are accepted."""
    values = {}
    for field, maximum in allowed.items():
        if field not in data:
            continue
        raw = data[field]
        if raw is None or (isinstance(raw, str) and not raw.strip()):
            if field in REQUIRED:
                return None, error(400, "VALIDATION_ERROR", f"{field} cannot be empty")
            values[field] = None
            continue
        if not isinstance(raw, str):
            return None, error(400, "VALIDATION_ERROR", f"{field} must be text")
        text = raw.strip()
        if field in UPPERCASE:
            text = text.upper()
        if len(text) > maximum or (field == "name" and len(text) < 2):
            return None, error(400, "VALIDATION_ERROR", f"{field} has an invalid length")
        if field in {"country_code", "registration_country", "default_currency"} and len(text) != maximum:
            return None, error(400, "VALIDATION_ERROR", f"{field} must be {maximum} letters")
        if field == "business_stage" and text not in BUSINESS_STAGES:
            return None, error(400, "VALIDATION_ERROR", "Business stage is not recognized")
        values[field] = text
    if not values:
        return None, error(400, "VALIDATION_ERROR", "No editable fields were provided")
    return values, None


# ---------------------------------------------------------------- edit

@tenancy_blueprint.patch("/organizations/<organization_id>")
@login_required
def update_organization(organization_id):
    current, _, entity, problem = authorize("organization", organization_id, "organization.update")
    if problem:
        return problem
    values, problem = clean_fields(request.get_json(silent=True) or {}, ORG_EDITABLE)
    if problem:
        return problem
    for field, value in values.items():
        if field in {"default_currency", "default_timezone", "preferred_language"} and value is None:
            continue  # these columns cannot be empty
        setattr(entity, field, value)
    audit(current.user_id, current.user_id, "organization.updated",
          {"organization_id": str(entity.id), "fields": sorted(values)})
    db.session.commit()
    return jsonify(status="ok", organization={"id": str(entity.id), "name": entity.name,
                                              "display_name": entity.display_name})


@tenancy_blueprint.patch("/businesses/<business_id>")
@login_required
def update_business(business_id):
    current, _, entity, problem = authorize("business", business_id, "business.update")
    if problem:
        return problem
    values, problem = clean_fields(request.get_json(silent=True) or {}, BUSINESS_EDITABLE)
    if problem:
        return problem
    for field, value in values.items():
        if field in {"business_stage", "default_currency", "timezone", "preferred_language"} and value is None:
            continue
        setattr(entity, field, value)
    audit(current.user_id, current.user_id, "business.updated",
          {"business_id": str(entity.id), "fields": sorted(values)})
    db.session.commit()
    return jsonify(status="ok", business={"id": str(entity.id), "name": entity.name,
                                          "stage": entity.business_stage})


# ------------------------------------------------------------- settings

def settings_row(scope, entity):
    if scope == "organization":
        row = db.session.query(OrganizationSettings).filter_by(organization_id=entity.id).first()
        if row is None:
            row = OrganizationSettings(organization_id=entity.id, settings={})
            db.session.add(row)
    else:
        row = db.session.query(BusinessSettings).filter_by(business_id=entity.id).first()
        if row is None:
            row = BusinessSettings(business_id=entity.id, settings={})
            db.session.add(row)
    return row


def read_settings(scope, scope_id):
    _, _, entity, problem = authorize(scope, scope_id, "settings.read")
    if problem:
        return problem
    row = settings_row(scope, entity)
    return jsonify(settings=row.settings or {})


def merge_settings(scope, scope_id):
    current, _, entity, problem = authorize(scope, scope_id, "settings.manage")
    if problem:
        return problem
    payload = (request.get_json(silent=True) or {}).get("settings")
    if not isinstance(payload, dict) or not payload:
        return error(400, "VALIDATION_ERROR", "Send an object named settings with at least one key")
    row = settings_row(scope, entity)
    merged = dict(row.settings or {})
    for key, value in payload.items():
        if not isinstance(key, str) or not key or len(key) > 64:
            return error(400, "VALIDATION_ERROR", "Setting names must be 1 to 64 characters")
        if value is None:
            merged.pop(key, None)
        else:
            merged[key] = value
    try:
        size = len(json.dumps(merged))
    except (TypeError, ValueError):
        return error(400, "VALIDATION_ERROR", "Settings must be valid JSON values")
    if size > MAX_SETTINGS_BYTES:
        return error(400, "VALIDATION_ERROR", "Settings are too large")
    row.settings = merged
    audit(current.user_id, current.user_id, f"{scope}.settings_updated",
          {f"{scope}_id": str(entity.id), "keys": sorted(payload)})
    db.session.commit()
    return jsonify(status="ok", settings=merged)


@tenancy_blueprint.get("/organizations/<organization_id>/settings")
@login_required
def organization_settings(organization_id):
    return read_settings("organization", organization_id)


@tenancy_blueprint.patch("/organizations/<organization_id>/settings")
@login_required
def update_organization_settings(organization_id):
    return merge_settings("organization", organization_id)


@tenancy_blueprint.get("/businesses/<business_id>/settings")
@login_required
def business_settings(business_id):
    return read_settings("business", business_id)


@tenancy_blueprint.patch("/businesses/<business_id>/settings")
@login_required
def update_business_settings(business_id):
    return merge_settings("business", business_id)


# -------------------------------------------------------------- members

def membership_model(scope):
    return OrganizationMembership if scope == "organization" else BusinessMembership


def scope_column(scope):
    model = membership_model(scope)
    return model.organization_id if scope == "organization" else model.business_id


def owner_count(scope, scope_id, excluding_user_id):
    model = membership_model(scope)
    return db.session.query(model).filter(
        scope_column(scope) == scope_id, model.membership_status == "active",
        model.role_code == OWNER_ROLE[scope], model.user_id != excluding_user_id).count()


def list_members(scope, scope_id):
    current, mine, entity, problem = authorize(scope, scope_id, "member.read")
    if problem:
        return problem
    model = membership_model(scope)
    rows = (db.session.query(model, User, UserProfile)
            .join(User, User.id == model.user_id)
            .outerjoin(UserProfile, UserProfile.user_id == User.id)
            .filter(scope_column(scope) == entity.id, model.membership_status == "active")
            .order_by(User.email).all())
    return jsonify(
        members=[{
            "user_id": str(user.id), "email": user.email,
            "display_name": profile.display_name if profile else None,
            "role_code": member.role_code,
            "joined_at": member.joined_at.isoformat() if member.joined_at else None,
            "is_you": user.id == current.user_id,
        } for member, user, profile in rows],
        your_role=mine.role_code,
        assignable_roles=list(ROLES[scope]),
        can_manage=role_allows(scope, mine.role_code, "member.manage"),
        can_invite=role_allows(scope, mine.role_code, "member.invite"),
    )


def change_member_role(scope, scope_id, user_id):
    current, mine, entity, problem = authorize(scope, scope_id, "member.manage")
    if problem:
        return problem
    target_id = parse_uuid(user_id)
    new_role = (request.get_json(silent=True) or {}).get("role_code")
    if new_role not in ROLES[scope]:
        return error(400, "VALIDATION_ERROR", "Role is not recognized")
    model = membership_model(scope)
    target = None if target_id is None else db.session.query(model).filter(
        scope_column(scope) == entity.id, model.user_id == target_id, model.membership_status == "active").first()
    if target is None:
        return error(404, "NOT_FOUND", "Member not found")
    if not can_manage_member(scope, mine.role_code, target.role_code, new_role):
        return error(403, "FORBIDDEN", "Your role cannot make this change")
    if target.role_code == OWNER_ROLE[scope] and new_role != target.role_code \
            and owner_count(scope, entity.id, target.user_id) == 0:
        return error(409, "LAST_OWNER", "There must be at least one owner. Make someone else an owner first.")
    previous = target.role_code
    target.role_code = new_role
    audit(current.user_id, target.user_id, f"{scope}.member_role_changed",
          {f"{scope}_id": str(entity.id), "from": previous, "to": new_role})
    db.session.commit()
    return jsonify(status="ok", user_id=str(target.user_id), role_code=new_role)


def deactivate_structure_memberships(business_ids, user_id):
    if not business_ids:
        return
    for membership_model_, parent_model, parent_fk in (
        (DepartmentMembership, BusinessDepartment, DepartmentMembership.department_id),
        (TeamMembership, BusinessTeam, TeamMembership.team_id),
        (BranchMembership, BusinessBranch, BranchMembership.branch_id),
    ):
        parent_ids = [row.id for row in db.session.query(parent_model.id).filter(
            parent_model.business_id.in_(business_ids))]
        if parent_ids:
            db.session.query(membership_model_).filter(
                parent_fk.in_(parent_ids), membership_model_.user_id == user_id,
                membership_model_.status == "active").update({"status": "removed"}, synchronize_session=False)


def remove_member(scope, scope_id, user_id):
    read_permission = "organization.read" if scope == "organization" else "business.read"
    current, mine, entity, problem = authorize(scope, scope_id, read_permission)
    if problem:
        return problem
    target_id = parse_uuid(user_id)
    model = membership_model(scope)
    target = None if target_id is None else db.session.query(model).filter(
        scope_column(scope) == entity.id, model.user_id == target_id, model.membership_status == "active").first()
    if target is None:
        return error(404, "NOT_FOUND", "Member not found")
    leaving = target.user_id == current.user_id
    if not leaving:
        if not role_allows(scope, mine.role_code, "member.manage"):
            return error(403, "FORBIDDEN", "You do not have permission to do this")
        if not can_manage_member(scope, mine.role_code, target.role_code):
            return error(403, "FORBIDDEN", "Your role cannot remove this member")
    if target.role_code == OWNER_ROLE[scope] and owner_count(scope, entity.id, target.user_id) == 0:
        return error(409, "LAST_OWNER", "There must be at least one owner. Make someone else an owner first.")
    now = datetime.now(timezone.utc)
    target.membership_status = "removed"
    target.removed_at = now
    if scope == "organization":
        business_ids = [row.id for row in db.session.query(Business.id).filter_by(organization_id=entity.id)]
        if business_ids:
            db.session.query(BusinessMembership).filter(
                BusinessMembership.business_id.in_(business_ids), BusinessMembership.user_id == target.user_id,
                BusinessMembership.membership_status == "active").update(
                {"membership_status": "removed", "removed_at": now}, synchronize_session=False)
        deactivate_structure_memberships(business_ids, target.user_id)
    else:
        deactivate_structure_memberships([entity.id], target.user_id)
    audit(current.user_id, target.user_id, f"{scope}.member_removed",
          {f"{scope}_id": str(entity.id), "left_voluntarily": leaving})
    db.session.commit()
    return jsonify(status="ok", message="Member removed")


@tenancy_blueprint.get("/organizations/<organization_id>/members")
@login_required
def organization_members(organization_id):
    return list_members("organization", organization_id)


@tenancy_blueprint.patch("/organizations/<organization_id>/members/<user_id>")
@login_required
def change_organization_member(organization_id, user_id):
    return change_member_role("organization", organization_id, user_id)


@tenancy_blueprint.delete("/organizations/<organization_id>/members/<user_id>")
@login_required
def remove_organization_member(organization_id, user_id):
    return remove_member("organization", organization_id, user_id)


@tenancy_blueprint.get("/businesses/<business_id>/members")
@login_required
def business_members(business_id):
    return list_members("business", business_id)


@tenancy_blueprint.patch("/businesses/<business_id>/members/<user_id>")
@login_required
def change_business_member(business_id, user_id):
    return change_member_role("business", business_id, user_id)


@tenancy_blueprint.delete("/businesses/<business_id>/members/<user_id>")
@login_required
def remove_business_member(business_id, user_id):
    return remove_member("business", business_id, user_id)


# ---------------------------------------------------------- invitations

def invitation_model(scope):
    return OrganizationInvitation if scope == "organization" else BusinessInvitation


def invitation_scope_column(scope):
    model = invitation_model(scope)
    return model.organization_id if scope == "organization" else model.business_id


def list_invitations(scope, scope_id):
    _, _, entity, problem = authorize(scope, scope_id, "member.read")
    if problem:
        return problem
    model = invitation_model(scope)
    now = datetime.now(timezone.utc)
    rows = db.session.query(model).filter(
        invitation_scope_column(scope) == entity.id, model.invitation_status == "pending_acceptance"
    ).order_by(model.created_at.desc()).all()
    pending = []
    for row in rows:
        expires_at = row.expires_at if row.expires_at.tzinfo else row.expires_at.replace(tzinfo=timezone.utc)
        if expires_at > now:
            pending.append({"id": str(row.id), "invitee_email": row.invitee_email,
                            "proposed_role": row.proposed_role_code, "expires_at": expires_at.isoformat()})
    return jsonify(invitations=pending)


def revoke_invitation(scope, scope_id, invitation_id):
    current, _, entity, problem = authorize(scope, scope_id, "member.invite")
    if problem:
        return problem
    model = invitation_model(scope)
    inv_id = parse_uuid(invitation_id)
    row = None if inv_id is None else db.session.query(model).filter(
        model.id == inv_id, invitation_scope_column(scope) == entity.id,
        model.invitation_status == "pending_acceptance").first()
    if row is None:
        return error(404, "NOT_FOUND", "Invitation not found")
    row.invitation_status = "revoked"
    row.revoked_at = datetime.now(timezone.utc)
    audit(current.user_id, current.user_id, f"{scope}.invitation_revoked",
          {f"{scope}_id": str(entity.id), "invitation_id": str(row.id)})
    db.session.commit()
    return jsonify(status="ok", message="Invitation revoked")


@tenancy_blueprint.get("/organizations/<organization_id>/invitations")
@login_required
def organization_invitations(organization_id):
    return list_invitations("organization", organization_id)


@tenancy_blueprint.delete("/organizations/<organization_id>/invitations/<invitation_id>")
@login_required
def revoke_organization_invitation(organization_id, invitation_id):
    return revoke_invitation("organization", organization_id, invitation_id)


@tenancy_blueprint.get("/businesses/<business_id>/invitations")
@login_required
def business_invitations(business_id):
    return list_invitations("business", business_id)


@tenancy_blueprint.delete("/businesses/<business_id>/invitations/<invitation_id>")
@login_required
def revoke_business_invitation(business_id, invitation_id):
    return revoke_invitation("business", business_id, invitation_id)