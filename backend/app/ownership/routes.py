"""Deterministic ownership and shareholder APIs."""

import uuid

from flask import Blueprint, jsonify, request

from ..auth.decorators import login_required
from ..auth.session_service import get_current_session
from ..businesses.models import BusinessMembership
from ..extensions import db
from ..ownership.models import BusinessShareholder
from ..ownership.calculations import validate_percentage, validate_total


ownership_blueprint = Blueprint("ownership", __name__)


@ownership_blueprint.get("/businesses/<business_id>/shareholders")
@login_required
def shareholders(business_id):
    current = get_current_session()
    try:
        bid = uuid.UUID(business_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404
    membership = db.session.query(BusinessMembership).filter_by(business_id=bid, user_id=current.user_id, membership_status="active").first()
    if not membership:
        return jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404
    rows = db.session.query(BusinessShareholder).filter_by(business_id=bid).all()
    return jsonify(shareholders=[{"id": str(row.id), "display_name": row.display_name,
                                  "shareholder_type": row.shareholder_type,
                                  "ownership_percentage": str(row.ownership_percentage),
                                  "status": row.status} for row in rows])


@ownership_blueprint.post("/businesses/<business_id>/shareholders")
@login_required
def propose_shareholder(business_id):
    current = get_current_session()
    try:
        bid = uuid.UUID(business_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404
    membership = db.session.query(BusinessMembership).filter_by(business_id=bid, user_id=current.user_id, membership_status="active").first()
    if not membership:
        return jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404
    data = request.get_json(silent=True) or {}
    name = str(data.get("display_name", "")).strip()
    shareholder_type = str(data.get("shareholder_type", "individual"))
    if len(name) < 2:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Shareholder name is required"}), 400
    try:
        percentage = validate_percentage(data.get("ownership_percentage", 0))
        existing = db.session.query(BusinessShareholder).filter_by(business_id=bid, status="confirmed").all()
        validate_total([row.ownership_percentage for row in existing] + [percentage])
    except ValueError as error:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": str(error)}), 400
    row = BusinessShareholder(business_id=bid, shareholder_type=shareholder_type,
                              display_name=name, ownership_percentage=percentage,
                              status="draft", evidence_reference=data.get("evidence_reference"))
    db.session.add(row)
    db.session.commit()
    return jsonify(status="ok", shareholder={"id": str(row.id), "status": row.status,
                                             "ownership_percentage": str(row.ownership_percentage)}), 201
