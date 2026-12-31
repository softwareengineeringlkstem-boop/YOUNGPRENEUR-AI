"""Invitation APIs: send, look up, accept and decline (Phase 4)."""

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from html import escape

from email_validator import EmailNotValidError, validate_email
from flask import Blueprint, current_app, jsonify, request

from ..auth.decorators import login_required
from ..auth.email import AppEmailProvider
from ..auth.session_service import get_current_session
from ..auth.tokens import normalize_email
from ..businesses.models import Business, BusinessMembership
from ..extensions import db
from ..extensions.limiter import limiter
from ..invitations.models import BusinessInvitation, OrganizationInvitation
from ..models import AuditLog, User, UserProfile
from ..organizations.models import Organization, OrganizationMembership
# from ..permissions.tenant import DEFAULT_ROLE, ROLES, authorize, can_grant, error
from ..tenancy.context import set_active_context


invitations_blueprint = Blueprint("invitations", __name__)
email_sender = AppEmailProvider()

INVITATION_HOURS = 72
ROLE_LABELS = {
    "organization_owner": "Owner", "organization_admin": "Administrator", "organization_member": "Member",
    "business_owner": "Owner", "business_admin": "Administrator", "business_manager": "Manager",
    "business_employee": "Employee", "business_viewer": "Viewer",
}


def aware(value):
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def hash_token(raw):
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def audit(actor_id, target_id, event_type, metadata):
    db.session.add(AuditLog(actor_user_id=actor_id, target_user_id=target_id, event_type=event_type,
                            outcome="success", safe_metadata=metadata))


def send_invitation_email(*, to_email, token, scope_name, inviter_name, role_code):
    link = f"{current_app.config['FRONTEND_URL']}/accept-invitation.html#token={token}"
    role = ROLE_LABELS.get(role_code, role_code)
    intro = f"{inviter_name} invited you to join {scope_name} as {role}."
    text = (f"{intro}\n\nOpen this link to review and accept the invitation:\n{link}\n\n"
            f"It expires in {INVITATION_HOURS} hours. If you do not know the sender, ignore this email.")
    html = (
        "<div style='font-family:Arial,sans-serif;max-width:480px'><h2>YOUNGPRENEUR AI</h2>"
        f"<p>{escape(intro)}</p>"
        f"<p><a href='{escape(link)}' style='display:inline-block;padding:12px 24px;background:#7040D8;"
        "color:#fff;text-decoration:none;border-radius:8px;font-weight:bold'>Review invitation</a></p>"
        f"<p style='color:#555;font-size:13px'>Button not working? Copy this link into your browser:<br>{escape(link)}</p>"
        f"<p style='color:#555;font-size:13px'>It expires in {INVITATION_HOURS} hours. "
        "If you do not know the sender, ignore this email.</p></div>")
    subject = f"You're invited to {scope_name} on YOUNGPRENEUR AI"
    try:
        return email_sender.send(to_email, subject, text, html)
    except TypeError:  # an older email.py without HTML support: send plain text instead
        return email_sender.send(to_email, subject, text)


def create_invitation(scope, scope_id):
    current, mine, entity, problem = authorize(scope, scope_id, "member.invite")
    if problem:
        return problem
    data = request.get_json(silent=True) or {}
    try:
        email = normalize_email(validate_email(str(data.get("invitee_email", "")), check_deliverability=False).normalized)
    except EmailNotValidError:
        return error(400, "VALIDATION_ERROR", "A valid invitee email is required")
    role = data.get("proposed_role") or DEFAULT_ROLE[scope]
    if role not in ROLES[scope]:
        return error(400, "VALIDATION_ERROR", "Role is not recognized")
    if not can_grant(scope, mine.role_code, role):
        return error(403, "FORBIDDEN", "Your role cannot invite someone with that role")

    membership_model = OrganizationMembership if scope == "organization" else BusinessMembership
    scope_column = membership_model.organization_id if scope == "organization" else membership_model.business_id
    existing_user = db.session.query(User).filter_by(normalized_email=email).first()
    if existing_user and db.session.query(membership_model).filter(
            scope_column == entity.id, membership_model.user_id == existing_user.id,
            membership_model.membership_status == "active").first():
        return error(409, "ALREADY_MEMBER", "That person is already a member")

    model = OrganizationInvitation if scope == "organization" else BusinessInvitation
    inv_column = model.organization_id if scope == "organization" else model.business_id
    now = datetime.now(timezone.utc)
    for old in db.session.query(model).filter(inv_column == entity.id, model.invitee_email == email,
                                              model.invitation_status == "pending_acceptance").all():
        old.invitation_status = "revoked"  # a new invitation replaces any open one
        old.revoked_at = now

    raw_token = secrets.token_urlsafe(32)
    fields = {"organization_id": entity.id} if scope == "organization" else {"business_id": entity.id}
    invitation = model(invitee_email=email, invited_user_id=existing_user.id if existing_user else None,
                       inviter_user_id=current.user_id, proposed_role_code=role,
                       token_hash=hash_token(raw_token), expires_at=now + timedelta(hours=INVITATION_HOURS), **fields)
    db.session.add(invitation)
    audit(current.user_id, existing_user.id if existing_user else None, f"{scope}.invitation_sent",
          {f"{scope}_id": str(entity.id), "role": role})
    db.session.commit()

    profile = db.session.query(UserProfile).filter_by(user_id=current.user_id).first()
    inviter = db.session.get(User, current.user_id)
    result = send_invitation_email(
        to_email=email, token=raw_token, scope_name=entity.name,
        inviter_name=(profile.display_name if profile else None) or inviter.email, role_code=role)
    return jsonify(status="ok", invitation_id=str(invitation.id), delivery=result.get("status", "unknown")), 201


@invitations_blueprint.post("/organizations/<organization_id>/invitations")
@login_required
@limiter.limit("30 per hour")
def create_org_invitation(organization_id):
    return create_invitation("organization", organization_id)


@invitations_blueprint.post("/businesses/<business_id>/invitations")
@login_required
@limiter.limit("30 per hour")
def create_business_invitation(business_id):
    return create_invitation("business", business_id)


# ------------------------------------------------- recipient side

INVALID = ("INVALID_TOKEN", "This invitation is invalid or has expired.")


def find_invitation(token):
    """Return (scope, invitation) for a usable pending invitation, else (None, None)."""
    if not isinstance(token, str) or len(token) < 32 or len(token) > 256:
        return None, None
    digest = hash_token(token)
    now = datetime.now(timezone.utc)
    for scope, model in (("organization", OrganizationInvitation), ("business", BusinessInvitation)):
        row = db.session.query(model).filter_by(token_hash=digest).first()
        if row and row.invitation_status == "pending_acceptance" and aware(row.expires_at) > now:
            return scope, row
    return None, None


def load_for_recipient():
    """Common checks for lookup/accept/decline. Returns (user, scope, invitation, entity, error)."""
    current = get_current_session()
    if current is None:
        return None, None, None, None, error(401, "UNAUTHENTICATED", "Authentication is required")
    scope, invitation = find_invitation((request.get_json(silent=True) or {}).get("token"))
    if invitation is None:
        return None, None, None, None, error(400, *INVALID)
    user = db.session.get(User, current.user_id)
    if user.email_verified_at is None or user.normalized_email != normalize_email(invitation.invitee_email):
        return None, None, None, None, error(
            403, "EMAIL_MISMATCH",
            "This invitation was sent to a different email address. Sign in with the invited account.")
    model = Organization if scope == "organization" else Business
    entity = db.session.get(model, invitation.organization_id if scope == "organization" else invitation.business_id)
    if entity is None or entity.deleted_at is not None:
        return None, None, None, None, error(400, *INVALID)
    return user, scope, invitation, entity, None


@invitations_blueprint.post("/invitations/lookup")
@login_required
@limiter.limit("60 per hour")
def lookup_invitation():
    user, scope, invitation, entity, problem = load_for_recipient()
    if problem:
        return problem
    profile = db.session.query(UserProfile).filter_by(user_id=invitation.inviter_user_id).first()
    return jsonify(invitation={
        "scope": scope, "name": entity.name, "role_code": invitation.proposed_role_code,
        "role_label": ROLE_LABELS.get(invitation.proposed_role_code, invitation.proposed_role_code),
        "inviter_name": profile.display_name if profile else None,
        "expires_at": aware(invitation.expires_at).isoformat()})


@invitations_blueprint.post("/invitations/accept")
@login_required
@limiter.limit("30 per hour")
def accept_invitation():
    user, scope, invitation, entity, problem = load_for_recipient()
    if problem:
        return problem
    now = datetime.now(timezone.utc)

    def join(model, **ids):
        """Create or reactivate a membership; never changes an active member's role."""
        row = db.session.query(model).filter_by(user_id=user.id, **ids).first()
        return row

    if scope == "business":
        organization_id = entity.organization_id
        org_row = join(OrganizationMembership, organization_id=organization_id)
        if org_row is None:
            db.session.add(OrganizationMembership(
                organization_id=organization_id, user_id=user.id, membership_status="active",
                role_code=DEFAULT_ROLE["organization"], invited_by_user_id=invitation.inviter_user_id, joined_at=now))
        elif org_row.membership_status != "active":
            org_row.membership_status = "active"
            org_row.role_code = DEFAULT_ROLE["organization"]
            org_row.joined_at, org_row.removed_at = now, None
        row = join(BusinessMembership, business_id=entity.id)
        if row is None:
            db.session.add(BusinessMembership(
                business_id=entity.id, user_id=user.id, membership_status="active",
                role_code=invitation.proposed_role_code, invited_by_user_id=invitation.inviter_user_id, joined_at=now))
        elif row.membership_status != "active":
            row.membership_status = "active"
            row.role_code = invitation.proposed_role_code
            row.joined_at, row.removed_at = now, None
    else:
        row = join(OrganizationMembership, organization_id=entity.id)
        if row is None:
            db.session.add(OrganizationMembership(
                organization_id=entity.id, user_id=user.id, membership_status="active",
                role_code=invitation.proposed_role_code, invited_by_user_id=invitation.inviter_user_id, joined_at=now))
        elif row.membership_status != "active":
            row.membership_status = "active"
            row.role_code = invitation.proposed_role_code
            row.joined_at, row.removed_at = now, None

    invitation.invitation_status = "accepted"
    invitation.accepted_at = now
    invitation.invited_user_id = user.id
    audit(user.id, invitation.inviter_user_id, f"{scope}.invitation_accepted",
          {f"{scope}_id": str(entity.id), "role": invitation.proposed_role_code})
    db.session.commit()
    if scope == "business":
        set_active_context(organization_id=entity.organization_id, business_id=entity.id)
    else:
        set_active_context(organization_id=entity.id)
    return jsonify(status="ok", scope=scope, name=entity.name, id=str(entity.id))


@invitations_blueprint.post("/invitations/decline")
@login_required
@limiter.limit("30 per hour")
def decline_invitation():
    user, scope, invitation, entity, problem = load_for_recipient()
    if problem:
        return problem
    invitation.invitation_status = "declined"
    invitation.rejected_at = datetime.now(timezone.utc)
    invitation.invited_user_id = user.id
    audit(user.id, invitation.inviter_user_id, f"{scope}.invitation_declined", {f"{scope}_id": str(entity.id)})
    db.session.commit()
    return jsonify(status="ok", message="Invitation declined")