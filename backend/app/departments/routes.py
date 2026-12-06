"""Tenant-scoped department APIs."""

import uuid

from flask import Blueprint, jsonify, request

from ..auth.decorators import login_required
from ..auth.session_service import get_current_session
from ..departments.models import BusinessDepartment
from ..businesses.models import BusinessMembership
from ..extensions import db


departments_blueprint = Blueprint("departments", __name__)


@departments_blueprint.get("/businesses/<business_id>/departments")
@login_required
def list_departments(business_id):
    current = get_current_session()
    try:
        bid = uuid.UUID(business_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404
    if not db.session.query(BusinessMembership).filter_by(business_id=bid, user_id=current.user_id, membership_status="active").first():
        return jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404
    rows = db.session.query(BusinessDepartment).filter_by(business_id=bid).all()
    return jsonify(departments=[{"id": str(row.id), "name": row.name, "status": row.status} for row in rows])


@departments_blueprint.post("/businesses/<business_id>/departments")
@login_required
def create_department(business_id):
    current = get_current_session()
    try:
        bid = uuid.UUID(business_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404
    if not db.session.query(BusinessMembership).filter_by(business_id=bid, user_id=current.user_id, membership_status="active").first():
        return jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    if len(name) < 2:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Department name is required"}), 400
    department = BusinessDepartment(business_id=bid, name=name,
                                    department_code=data.get("department_code"),
                                    description=data.get("description"))
    db.session.add(department)
    db.session.commit()
    return jsonify(status="ok", department={"id": str(department.id), "name": department.name}), 201
