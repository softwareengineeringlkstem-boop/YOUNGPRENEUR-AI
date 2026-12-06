"""Reusable tenant membership and scope checks."""

import uuid

from ..extensions import db
from ..organizations.models import OrganizationMembership
from ..businesses.models import Business, BusinessMembership


def require_organization_membership(user_id, organization_id):
    try:
        oid = uuid.UUID(str(organization_id))
    except (TypeError, ValueError):
        return None
    return db.session.query(OrganizationMembership).filter_by(
        organization_id=oid, user_id=user_id, membership_status="active"
    ).first()


def require_business_membership(user_id, business_id):
    try:
        bid = uuid.UUID(str(business_id))
    except (TypeError, ValueError):
        return None
    membership = db.session.query(BusinessMembership).filter_by(
        business_id=bid, user_id=user_id, membership_status="active"
    ).first()
    if not membership:
        return None
    business = db.session.get(Business, bid)
    if not business:
        return None
    org_membership = require_organization_membership(user_id, business.organization_id)
    if not org_membership:
        return None
    return membership
