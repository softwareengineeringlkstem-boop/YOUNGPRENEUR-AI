"""Organization and organization-level API routes."""

import uuid
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request, session

from ..auth.decorators import login_required
from ..auth.session_service import get_current_session
from ..extensions import db
from ..organizations.models import Organization, OrganizationMembership, OrganizationSettings, OrganizationStatusHistory
from ..tenancy.context import set_active_context


organizations_blueprint = Blueprint("organizations", __name__)


ALLOWED_TYPES = {"individual_enterprise", "startup", "private_company", "public_company", "partnership", "sole_proprietorship", "llp", "cooperative", "non_profit", "social_enterprise", "holding_company", "business_group", "educational_institution", "other"}
ALLOWED_STATUSES = {"draft", "active", "restricted", "suspended", "archived", "deletion_pending", "deleted"}


def next_reference(prefix: str) -> str:
    count = db.session.query(Organization if prefix == "ORG" else Organization).count()
    return f"{prefix}-2026-{count + 1:06d}"


@organizations_blueprint.post("/organizations")
@login_required
def create_organization():
    current = get_current_session()
    if not current:
        return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    org_type = str(data.get("organization_type", "individual_enterprise"))
    if len(name) < 2 or len(name) > 180:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Organization name must contain 2 to 180 characters"}), 400
    if org_type not in ALLOWED_TYPES:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Organization type is not recognized"}), 400

    organization = Organization(
        organization_reference=next_reference("ORG"), name=name,
        display_name=str(data.get("display_name") or name).strip(), organization_type=org_type,
        description=data.get("description"), industry=data.get("industry"), country_code=data.get("country_code"),
        region=data.get("region"), city=data.get("city"), website=data.get("website"), contact_email=data.get("contact_email"),
        contact_phone=data.get("contact_phone"), default_currency=str(data.get("default_currency") or "KES").upper()[:3],
        default_timezone=str(data.get("default_timezone") or "Africa/Nairobi"), preferred_language=str(data.get("preferred_language") or "en")[:16],
        created_by_user_id=current.user_id,
    )
    db.session.add(organization)
    db.session.flush()
    membership = OrganizationMembership(organization_id=organization.id, user_id=current.user_id,
                                        membership_status="active", invited_by_user_id=current.user_id,
                                        joined_at=datetime.now(timezone.utc))
    db.session.add(membership)
    db.session.add(OrganizationSettings(organization_id=organization.id, settings={}))
    db.session.add(OrganizationStatusHistory(organization_id=organization.id, new_status="active",
                                             changed_by_user_id=current.user_id, reason="Organization created"))
    db.session.commit()
    set_active_context(organization_id=organization.id)
    return jsonify(organization={"id": str(organization.id), "organization_reference": organization.organization_reference,
                                "name": organization.name, "status": organization.organization_status}), 201


@organizations_blueprint.get("/organizations")
@login_required
def list_organizations():
    current = get_current_session()
    if not current:
        return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401
    memberships = db.session.query(OrganizationMembership).filter_by(user_id=current.user_id, membership_status="active").all()
    ids = [membership.organization_id for membership in memberships]
    rows = db.session.query(Organization).filter(Organization.id.in_(ids), Organization.deleted_at.is_(None)).order_by(Organization.name).all()
    return jsonify(organizations=[{"id": str(row.id), "organization_reference": row.organization_reference,
                                  "name": row.name, "status": row.organization_status} for row in rows])


@organizations_blueprint.get("/organizations/<organization_id>")
@login_required
def get_organization(organization_id):
    current = get_current_session()
    try:
        oid = uuid.UUID(organization_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Organization not found"}), 404
    membership = db.session.query(OrganizationMembership).filter_by(organization_id=oid, user_id=current.user_id, membership_status="active").first()
    if not membership:
        return jsonify(error={"code": "NOT_FOUND", "message": "Organization not found"}), 404
    row = db.session.get(Organization, oid)
    return jsonify(organization={"id": str(row.id), "organization_reference": row.organization_reference,
                                "name": row.name, "display_name": row.display_name,
                                "organization_type": row.organization_type, "country_code": row.country_code,
                                "default_currency": row.default_currency, "status": row.organization_status})
