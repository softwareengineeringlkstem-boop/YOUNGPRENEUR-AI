"""Business-scoped authorization for Phase 9."""

import uuid
from flask import jsonify

from ..auth.session_service import get_current_session
from ..businesses.models import Business, BusinessMembership
from ..organizations.models import OrganizationMembership
from ..extensions import db


EDIT_ROLES = {"owner", "founder", "cofounder", "administrator", "ceo", "director", "department_head", "manager"}


def get_authorized_business(business_id, edit=False):
    current = get_current_session()
    if current is None:
        return None, None, (jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401)
    try:
        bid = uuid.UUID(str(business_id))
    except (TypeError, ValueError):
        return current, None, (jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404)
    business = db.session.get(Business, bid)
    membership = db.session.query(BusinessMembership).filter_by(business_id=bid, user_id=current.user_id, membership_status="active").first()
    if not business or business.deleted_at or not membership:
        return current, None, (jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404)
    # Business membership is the resource boundary. Organization membership is additional context, not required for a directly authorized business workspace.
    role = "owner" if business.created_by_user_id == current.user_id else "member"
    if edit and role not in EDIT_ROLES:
        return current, None, (jsonify(error={"code": "FORBIDDEN", "message": "Business edit permission is required"}), 403)
    return current, business, None


def log_bos_event(business_id, actor_user_id, event_type, resource_type, resource_id=None, previous=None, new=None, metadata=None):
    from .models import BOSAuditEvent
    db.session.add(BOSAuditEvent(business_id=business_id, actor_user_id=actor_user_id,
                                 event_type=event_type, resource_type=resource_type,
                                 resource_id=resource_id, previous_state=previous,
                                 new_state=new, metadata_json=metadata or {}))
