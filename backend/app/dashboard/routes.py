"""Permission-aware executive dashboard overview and activity APIs."""

from flask import Blueprint, jsonify, session

from ..auth.decorators import login_required
from ..auth.session_service import get_current_session
from ..extensions import db
from ..models import User, UserProfile
from ..organizations.models import Organization, OrganizationMembership
from ..businesses.models import Business, BusinessMembership


dashboard_blueprint = Blueprint("dashboard", __name__)


@dashboard_blueprint.get("/dashboard/overview")
@login_required
def overview():
    current = get_current_session()
    if not current:
        return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401

    user = db.session.get(User, current.user_id)
    profile = db.session.query(UserProfile).filter_by(user_id=user.id).first()

    org_memberships = db.session.query(OrganizationMembership).filter_by(user_id=user.id, membership_status="active").all()
    organization_ids = [row.organization_id for row in org_memberships]
    organizations = db.session.query(Organization).filter(Organization.id.in_(organization_ids), Organization.deleted_at.is_(None)).all()

    business_memberships = db.session.query(BusinessMembership).filter_by(user_id=user.id, membership_status="active").all()
    business_ids = [row.business_id for row in business_memberships]
    businesses = db.session.query(Business).filter(Business.id.in_(business_ids), Business.deleted_at.is_(None)).all()

    context = {"organization_id": None, "organization_name": None,
               "business_id": None, "business_name": None}
    organization_id = session.get("organization_id")
    business_id = session.get("business_id")
    if organization_id:
        try:
            import uuid
            organization = db.session.get(Organization, uuid.UUID(organization_id))
            if organization and organization.id in organization_ids:
                context["organization_id"] = str(organization.id)
                context["organization_name"] = organization.name
        except (TypeError, ValueError):
            pass
    if business_id:
        try:
            import uuid
            business = db.session.get(Business, uuid.UUID(business_id))
            if business and business.id in business_ids:
                context["business_id"] = str(business.id)
                context["business_name"] = business.name
        except (TypeError, ValueError):
            pass

    return jsonify(
        user={"id": str(user.id), "display_name": profile.display_name if profile else None,
              "email_verified": user.email_verified_at is not None},
        context=context,
        summary={"organization_count": len(organizations), "business_count": len(businesses),
                 "pending_invitations": 0, "active_memberships": len(org_memberships) + len(business_memberships)},
        onboarding={"profile_completed": profile is not None and bool(profile.display_name),
                    "organization_available": bool(organizations),
                    "business_available": bool(businesses)},
        modules={"academy": "planned", "incubator": "planned", "business_os": "planned",
                 "ai_executives": "planned", "intelligence": "planned"},
        performance={"status": "unavailable", "message": "Business performance data is available only after operations modules are implemented."},
    )


@dashboard_blueprint.get("/dashboard/getting-started")
@login_required
def getting_started():
    current = get_current_session()
    user = db.session.get(User, current.user_id)
    profile = db.session.query(UserProfile).filter_by(user_id=user.id).first()
    organization_count = db.session.query(OrganizationMembership).filter_by(user_id=user.id, membership_status="active").count()
    business_count = db.session.query(BusinessMembership).filter_by(user_id=user.id, membership_status="active").count()
    return jsonify(checklist=[
        {"id": "profile", "title": "Complete your profile", "completed": bool(profile and profile.display_name)},
        {"id": "organization", "title": "Create or join an organization", "completed": organization_count > 0},
        {"id": "business", "title": "Create or join a business", "completed": business_count > 0},
        {"id": "academy", "title": "Explore entrepreneurship learning", "completed": False, "planned": True},
    ])


@dashboard_blueprint.get("/dashboard/activity")
@login_required
def activity():
    current = get_current_session()
    return jsonify(activity=[], message="Recent activity requires authorized organization/business audit events.")
