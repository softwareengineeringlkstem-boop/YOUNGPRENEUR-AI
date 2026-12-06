"""Organization and business invitation foundation APIs."""

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify, request

from ..auth.decorators import login_required
from ..auth.session_service import get_current_session
from ..auth.tokens import normalize_email
from ..extensions import db
from ..organizations.models import OrganizationMembership
from ..businesses.models import BusinessMembership
from ..invitations.models import OrganizationInvitation, BusinessInvitation


invitations_blueprint = Blueprint("invitations", __name__)


@invitations_blueprint.post("/organizations/<organization_id>/invitations")
@login_required
def create_org_invitation(organization_id):
    current = get_current_session()
    try:
        oid = uuid.UUID(organization_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Organization not found"}), 404
    membership = db.session.query(OrganizationMembership).filter_by(organization_id=oid, user_id=current.user_id, membership_status="active").first()
    if not membership:
        return jsonify(error={"code": "NOT_FOUND", "message": "Organization not found"}), 404
    data = request.get_json(silent=True) or {}
    email = normalize_email(str(data.get("invitee_email", "")))
    role = str(data.get("proposed_role", "organization_member"))
    if "@" not in email:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "A valid invitee email is required"}), 400
    raw_token = secrets.token_urlsafe(32)
    invitation = OrganizationInvitation(organization_id=oid, invitee_email=email,
        inviter_user_id=current.user_id, proposed_role_code=role,
        token_hash=hashlib.sha256(raw_token.encode()).hexdigest(),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=72))
    db.session.add(invitation)
    db.session.commit()
    return jsonify(status="ok", invitation_id=str(invitation.id), delivery="mock-not-sent"), 201


@invitations_blueprint.post("/businesses/<business_id>/invitations")
@login_required
def create_business_invitation(business_id):
    current = get_current_session()
    try:
        bid = uuid.UUID(business_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404
    membership = db.session.query(BusinessMembership).filter_by(business_id=bid, user_id=current.user_id, membership_status="active").first()
    if not membership:
        return jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404
    data = request.get_json(silent=True) or {}
    email = normalize_email(str(data.get("invitee_email", "")))
    role = str(data.get("proposed_role", "business_employee"))
    if "@" not in email:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "A valid invitee email is required"}), 400
    raw_token = secrets.token_urlsafe(32)
    invitation = BusinessInvitation(business_id=bid, invitee_email=email,
        inviter_user_id=current.user_id, proposed_role_code=role,
        token_hash=hashlib.sha256(raw_token.encode()).hexdigest(),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=72))
    db.session.add(invitation)
    db.session.commit()
    return jsonify(status="ok", invitation_id=str(invitation.id), delivery="mock-not-sent"), 201
