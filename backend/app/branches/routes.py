"""Tenant-scoped branch APIs."""

import uuid

from flask import Blueprint, jsonify, request

from ..auth.decorators import login_required
from ..auth.session_service import get_current_session
from ..branches.models import BusinessBranch
from ..businesses.models import BusinessMembership
from ..extensions import db


branches_blueprint = Blueprint("branches", __name__)


@branches_blueprint.get("/businesses/<business_id>/branches")
@login_required
def list_branches(business_id):
    current = get_current_session()
    try:
        bid = uuid.UUID(business_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404
    membership = db.session.query(BusinessMembership).filter_by(business_id=bid, user_id=current.user_id, membership_status="active").first()
    if not membership:
        return jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404
    rows = db.session.query(BusinessBranch).filter_by(business_id=bid).all()
    return jsonify(branches=[{"id": str(row.id), "name": row.name, "status": row.status} for row in rows])


@branches_blueprint.post("/businesses/<business_id>/branches")
@login_required
def create_branch(business_id):
    current = get_current_session()
    try:
        bid = uuid.UUID(business_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404
    membership = db.session.query(BusinessMembership).filter_by(business_id=bid, user_id=current.user_id, membership_status="active").first()
    if not membership:
        return jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    if len(name) < 2:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Branch name is required"}), 400
    branch = BusinessBranch(business_id=bid, name=name, branch_code=data.get("branch_code"),
                            branch_type=data.get("branch_type"), description=data.get("description"),
                            country_code=data.get("country_code"), region=data.get("region"),
                            city=data.get("city"), address=data.get("address"))
    db.session.add(branch)
    db.session.commit()
    return jsonify(status="ok", branch={"id": str(branch.id), "name": branch.name}), 201
