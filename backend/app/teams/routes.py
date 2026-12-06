"""Tenant-scoped team APIs."""

import uuid

from flask import Blueprint, jsonify, request

from ..auth.decorators import login_required
from ..auth.session_service import get_current_session
from ..teams.models import BusinessTeam
from ..businesses.models import BusinessMembership
from ..extensions import db


teams_blueprint = Blueprint("teams", __name__)


@teams_blueprint.get("/businesses/<business_id>/teams")
@login_required
def list_teams(business_id):
    current = get_current_session()
    try:
        bid = uuid.UUID(business_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404
    if not db.session.query(BusinessMembership).filter_by(business_id=bid, user_id=current.user_id, membership_status="active").first():
        return jsonify(error={"code": "NOT_FOUND", "message": "Business not found"}), 404
    rows = db.session.query(BusinessTeam).filter_by(business_id=bid).all()
    return jsonify(teams=[{"id": str(row.id), "name": row.name, "status": row.status} for row in rows])


@teams_blueprint.post("/businesses/<business_id>/teams")
@login_required
def create_team(business_id):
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
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Team name is required"}), 400
    team = BusinessTeam(business_id=bid, name=name, department_id=data.get("department_id"), description=data.get("description"))
    db.session.add(team)
    db.session.commit()
    return jsonify(status="ok", team={"id": str(team.id), "name": team.name}), 201
