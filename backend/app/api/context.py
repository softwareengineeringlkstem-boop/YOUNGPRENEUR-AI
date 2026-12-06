"""Authenticated organization/business context APIs."""

import uuid

from flask import Blueprint, jsonify, request, session

from ..auth.decorators import login_required
from ..auth.session_service import get_current_session
from ..businesses.models import Business, BusinessMembership
from ..extensions import db
from ..organizations.models import Organization, OrganizationMembership


context_blueprint = Blueprint("context", __name__)


@context_blueprint.get("/user/organizations")
@login_required
def user_organizations():
    current = get_current_session()
    memberships = db.session.query(OrganizationMembership).filter_by(user_id=current.user_id, membership_status="active").all()
    ids = [row.organization_id for row in memberships]
    rows = db.session.query(Organization).filter(Organization.id.in_(ids), Organization.deleted_at.is_(None)).all()
    return jsonify(organizations=[{"id": str(row.id), "name": row.name} for row in rows])


@context_blueprint.get("/user/businesses")
@login_required
def user_businesses():
    current = get_current_session()
    memberships = db.session.query(BusinessMembership).filter_by(user_id=current.user_id, membership_status="active").all()
    ids = [row.business_id for row in memberships]
    rows = db.session.query(Business).filter(Business.id.in_(ids), Business.deleted_at.is_(None)).all()
    return jsonify(businesses=[{"id": str(row.id), "name": row.name, "organization_id": str(row.organization_id)} for row in rows])


@context_blueprint.get("/user/active-context")
@login_required
def active_context():
    return jsonify(organization_id=session.get("organization_id"), business_id=session.get("business_id"))


@context_blueprint.post("/user/active-context")
@login_required
def switch_context():
    current = get_current_session()
    data = request.get_json(silent=True) or {}
    organization_id = data.get("organization_id")
    business_id = data.get("business_id")

    if business_id:
        try:
            bid = uuid.UUID(str(business_id))
        except (TypeError, ValueError):
            return jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404
        membership = db.session.query(BusinessMembership).filter_by(business_id=bid, user_id=current.user_id, membership_status="active").first()
        if not membership:
            return jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404
        business = db.session.get(Business, bid)
        session["organization_id"] = str(business.organization_id)
        session["business_id"] = str(business.id)
        return jsonify(status="ok", organization_id=str(business.organization_id), business_id=str(business.id))

    if organization_id:
        try:
            oid = uuid.UUID(str(organization_id))
        except (TypeError, ValueError):
            return jsonify(error={"code": "NOT_FOUND", "message": "Organization not found"}), 404
        membership = db.session.query(OrganizationMembership).filter_by(organization_id=oid, user_id=current.user_id, membership_status="active").first()
        if not membership:
            return jsonify(error={"code": "NOT_FOUND", "message": "Organization not found"}), 404
        session["organization_id"] = str(oid)
        session.pop("business_id", None)
        return jsonify(status="ok", organization_id=str(oid), business_id=None)

    return jsonify(error={"code": "VALIDATION_ERROR", "message": "An organization or business context is required"}), 400
