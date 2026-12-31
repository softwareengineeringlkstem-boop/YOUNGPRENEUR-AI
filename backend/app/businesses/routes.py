"""Business creation, listing and context APIs."""

import uuid
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from ..auth.decorators import login_required
from ..auth.session_service import get_current_session
from ..extensions import db
from ..organizations.models import Organization, OrganizationMembership
from ..businesses.models import Business, BusinessMembership, BusinessSettings, BusinessStatusHistory
from ..tenancy.context import set_active_context


businesses_blueprint = Blueprint("businesses", __name__)


BUSINESS_STAGES = {"idea", "research", "validation", "pre_startup", "startup", "early_operations", "growth", "expansion", "established", "mature", "restructuring", "dormant", "closed"}
BUSINESS_STATUSES = {"draft", "active", "restricted", "suspended", "dormant", "closed", "archived", "deletion_pending", "deleted"}


@businesses_blueprint.post("/organizations/<organization_id>/businesses")
@login_required
def create_business(organization_id):
    current = get_current_session()
    if not current:
        return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401
    try:
        oid = uuid.UUID(organization_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Organization not found"}), 404
    membership = db.session.query(OrganizationMembership).filter_by(organization_id=oid, user_id=current.user_id, membership_status="active").first()
    if not membership:
        return jsonify(error={"code": "NOT_FOUND", "message": "Organization not found"}), 404

    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    stage = str(data.get("business_stage", "idea"))
    if len(name) < 2 or len(name) > 180:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Business name must contain 2 to 180 characters"}), 400
    if stage not in BUSINESS_STAGES:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Business stage is not recognized"}), 400

    count = db.session.query(Business).filter_by(organization_id=oid).count()
    business = Business(
        business_reference=f"BUS-2026-{count + 1:06d}", organization_id=oid, name=name,
        trading_name=data.get("trading_name"), description=data.get("description"),
        business_category=data.get("business_category"), industry=data.get("industry"), business_stage=stage,
        legal_entity_type=data.get("legal_entity_type"), registration_country=data.get("registration_country"),
        registration_number=data.get("registration_number"), registration_status="unverified",
        website=data.get("website"), business_email=data.get("business_email"), business_phone=data.get("business_phone"),
        country_code=data.get("country_code"), region=data.get("region"), city=data.get("city"),
        physical_address=data.get("physical_address"), postal_address=data.get("postal_address"),
        default_currency=str(data.get("default_currency") or "KES").upper()[:3],
        timezone=str(data.get("timezone") or "Africa/Nairobi")[:64],
        preferred_language=str(data.get("preferred_language") or "en")[:16],
        business_status="draft", created_by_user_id=current.user_id,
    )
    db.session.add(business)
    db.session.flush()
    db.session.add(BusinessMembership(business_id=business.id, user_id=current.user_id,
                                      membership_status="active", role_code="business_owner",
                                      invited_by_user_id=current.user_id, joined_at=datetime.now(timezone.utc)))

    
    db.session.add(BusinessSettings(business_id=business.id, settings={}))
    db.session.add(BusinessStatusHistory(business_id=business.id, new_status="draft",
                                         changed_by_user_id=current.user_id, reason="Business created"))
    db.session.commit()
    set_active_context(organization_id=oid, business_id=business.id)
    return jsonify(business={"id": str(business.id), "business_reference": business.business_reference,
                             "name": business.name, "status": business.business_status,
                             "stage": business.business_stage}), 201


@businesses_blueprint.get("/organizations/<organization_id>/businesses")
@login_required
def list_businesses(organization_id):
    current = get_current_session()
    try:
        oid = uuid.UUID(organization_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Organization not found"}), 404
    membership = db.session.query(OrganizationMembership).filter_by(organization_id=oid, user_id=current.user_id, membership_status="active").first()
    if not membership:
        return jsonify(error={"code": "NOT_FOUND", "message": "Organization not found"}), 404

    memberships = db.session.query(BusinessMembership).filter_by(user_id=current.user_id, membership_status="active").all()
    business_ids = [row.business_id for row in memberships]
    rows = db.session.query(Business).filter(Business.id.in_(business_ids), Business.organization_id == oid,
                                             Business.deleted_at.is_(None)).order_by(Business.name).all()
    return jsonify(businesses=[{"id": str(row.id), "business_reference": row.business_reference,
                                "name": row.name, "status": row.business_status,
                                "stage": row.business_stage} for row in rows])


@businesses_blueprint.get("/businesses/<business_id>")
@login_required
def get_business(business_id):
    current = get_current_session()
    try:
        bid = uuid.UUID(business_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404
    membership = db.session.query(BusinessMembership).filter_by(business_id=bid, user_id=current.user_id, membership_status="active").first()
    if not membership:
        return jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404
    row = db.session.get(Business, bid)
    return jsonify(business={"id": str(row.id), "business_reference": row.business_reference,
                             "organization_id": str(row.organization_id), "name": row.name,
                             "trading_name": row.trading_name, "status": row.business_status,
                             "stage": row.business_stage, "registration_status": row.registration_status,
                             "country_code": row.country_code, "default_currency": row.default_currency})
