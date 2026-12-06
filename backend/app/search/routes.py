"""Permission-aware search for currently implemented tenant resources."""

from flask import Blueprint, jsonify, request

from ..auth.decorators import login_required
from ..auth.session_service import get_current_session
from ..extensions import db
from ..organizations.models import Organization, OrganizationMembership
from ..businesses.models import Business, BusinessMembership


search_blueprint = Blueprint("search", __name__)


@search_blueprint.get("/search")
@login_required
def search():
    current = get_current_session()
    query = str(request.args.get("q", "")).strip()
    limit = max(1, min(int(request.args.get("limit", 20)), 50))
    if len(query) < 2:
        return jsonify(results=[], message="Enter at least two characters")

    org_memberships = db.session.query(OrganizationMembership).filter_by(user_id=current.user_id, membership_status="active").all()
    org_ids = [row.organization_id for row in org_memberships]
    organizations = db.session.query(Organization).filter(
        Organization.id.in_(org_ids), Organization.deleted_at.is_(None),
        Organization.name.ilike(f"%{query}%")
    ).limit(limit).all()

    business_memberships = db.session.query(BusinessMembership).filter_by(user_id=current.user_id, membership_status="active").all()
    business_ids = [row.business_id for row in business_memberships]
    businesses = db.session.query(Business).filter(
        Business.id.in_(business_ids), Business.deleted_at.is_(None),
        Business.name.ilike(f"%{query}%")
    ).limit(limit).all()

    results = [{"type": "organization", "id": str(row.id), "title": row.name,
                "description": row.organization_status, "url": f"/organization-details.html?id={row.id}"}
               for row in organizations]
    results.extend({"type": "business", "id": str(row.id), "title": row.name,
                    "description": f"{row.business_stage} · {row.business_status}",
                    "url": f"/business-details.html?id={row.id}"} for row in businesses)
    return jsonify(results=results[:limit])
