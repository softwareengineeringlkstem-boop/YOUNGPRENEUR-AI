"""Phase 9 BOS REST APIs."""

import uuid
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from ..auth.session_service import get_current_session
from ..businesses.models import Business, BusinessMembership, BusinessSettings
from ..departments.models import BusinessDepartment, DepartmentMembership
from ..teams.models import BusinessTeam, TeamMembership
from ..notifications.models import Notification
from ..extensions import db
from .policies import get_authorized_business, log_bos_event
from .models import (
    BOSPosition, BOSBusinessRole, BOSObjective, BOSKeyResult, BOSProcess, BOSSOP,
    BOSWorkflow, BOSWorkflowInstance, BOSTask, BOSCalendarEvent, BOSDocument,
    BOSDocumentVersion, BOSApproval, BOSAuditEvent, BOSRecommendation,
    BOSBusinessSettings, BOSFormDefinition, BOSFormSubmission, BOSPolicy,
    BOSAnnouncement, BOSAnnouncementRead, BOSAIActionProposal,
)

bos_blueprint = Blueprint("business_os", __name__)


def valid_uuid(value):
    try:
        return uuid.UUID(str(value))
    except (TypeError, ValueError):
        return None


def body():
    value = request.get_json(silent=True)
    if not isinstance(value, dict):
        return None, (jsonify(error={"code": "VALIDATION_ERROR", "message": "A JSON object is required"}), 400)
    if len(request.get_data(cache=True)) > 65536:
        return None, (jsonify(error={"code": "PAYLOAD_TOO_LARGE", "message": "Request body is too large"}), 413)
    return value, None


def text(value, field, limit=180, required=False):
    if value is None:
        return None, None
    if not isinstance(value, str):
        return None, f"{field} must be text"
    value = value.strip()
    if required and not value:
        return None, f"{field} is required"
    if len(value) > limit:
        return None, f"{field} must be at most {limit} characters"
    return value, None


def iso(value, field):
    if value in (None, ""):
        return None, None
    if not isinstance(value, str):
        return None, f"{field} must be an ISO-8601 datetime"
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return (parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed), None
    except ValueError:
        return None, f"{field} must be an ISO-8601 datetime"


def serialize_business(row):
    return {"id": str(row.id), "business_reference": row.business_reference, "name": row.name,
            "trading_name": row.trading_name, "description": row.description, "industry": row.industry,
            "business_category": row.business_category, "business_stage": row.business_stage,
            "country_code": row.country_code, "region": row.region, "city": row.city,
            "default_currency": row.default_currency, "timezone": row.timezone,
            "preferred_language": row.preferred_language, "status": row.business_status,
            "registration_status": row.registration_status, "created_at": row.created_at.isoformat(),
            "updated_at": row.updated_at.isoformat()}


@bos_blueprint.get("/business-os/businesses")
def businesses():
    current = get_current_session()
    if current is None:
        return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401
    memberships = db.session.query(BusinessMembership).filter_by(user_id=current.user_id, membership_status="active").all()
    ids = [row.business_id for row in memberships]
    rows = db.session.query(Business).filter(Business.id.in_(ids), Business.deleted_at.is_(None)).order_by(Business.name).all()
    return jsonify(businesses=[serialize_business(row) for row in rows])


@bos_blueprint.get("/business-os/dashboard")
def dashboard():
    business_id = request.args.get("business_id")
    if not business_id:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "business_id is required"}), 400
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    now = datetime.now(timezone.utc)
    departments = db.session.query(BusinessDepartment).filter_by(business_id=business.id, status="active").count()
    teams = db.session.query(BusinessTeam).filter_by(business_id=business.id, status="active").count()
    processes = db.session.query(BOSProcess).filter(BOSProcess.business_id == business.id, BOSProcess.status.in_(["active", "published"])).count()
    sops = db.session.query(BOSSOP).filter(BOSSOP.business_id == business.id, BOSSOP.status == "published").count()
    tasks = db.session.query(BOSTask).filter_by(business_id=business.id).all()
    approvals = db.session.query(BOSApproval).filter_by(business_id=business.id, status="pending").count()
    return jsonify(business=serialize_business(business), summary={
        "departments": departments, "teams": teams, "active_processes": processes,
        "published_sops": sops, "pending_approvals": approvals,
        "outstanding_tasks": sum(row.status not in {"completed", "cancelled"} for row in tasks),
        "overdue_tasks": sum(row.status not in {"completed", "cancelled"} and row.due_at is not None and row.due_at.replace(tzinfo=timezone.utc if row.due_at.tzinfo is None else row.due_at.tzinfo) < now for row in tasks),
    }, recent_activity=[{"id": str(row.id), "event_type": row.event_type, "resource_type": row.resource_type,
                         "created_at": row.created_at.isoformat()} for row in db.session.query(BOSAuditEvent).filter_by(business_id=business.id).order_by(BOSAuditEvent.created_at.desc()).limit(12).all()],
       unread_notifications=db.session.query(Notification).filter_by(user_id=current.user_id, business_id=business.id).filter(Notification.read_at.is_(None)).count())


@bos_blueprint.get("/business-os/businesses/<business_id>")
def get_business(business_id):
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    settings = db.session.query(BusinessSettings).filter_by(business_id=business.id).first()
    return jsonify(business=serialize_business(business), settings=settings.settings if settings else {})


@bos_blueprint.patch("/business-os/businesses/<business_id>")
def update_business(business_id):
    current, business, error = get_authorized_business(business_id, edit=True)
    if error:
        return error
    data, error = body()
    if error:
        return error
    allowed = ("name", "trading_name", "description", "industry", "business_category", "country_code", "region", "city", "physical_address", "website", "business_email", "business_phone", "default_currency", "timezone", "preferred_language")
    for field in allowed:
        if field in data:
            value, issue = text(data[field], field, 255 if field not in {"description", "physical_address"} else 8000)
            if issue:
                return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
            setattr(business, field, value)
    if "default_currency" in data:
        business.default_currency = str(data["default_currency"] or "KES")[:3].upper()
    log_bos_event(business.id, current.user_id, "business_profile_updated", "business", business.id)
    db.session.commit()
    return jsonify(business=serialize_business(business))


@bos_blueprint.route("/business-os/departments", methods=["GET", "POST"])
def departments():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "POST":
        data, error = body()
        if error:
            return error
        name, issue = text(data.get("name"), "name", 180, True)
        if issue:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
        parent = valid_uuid(data.get("parent_department_id"))
        department = BusinessDepartment(business_id=business.id, parent_department_id=parent,
                                        name=name, department_code=text(data.get("department_code") or "", "department_code", 32)[0],
                                        description=data.get("description") if isinstance(data.get("description"), str) else None)
        db.session.add(department)
        db.session.flush()
        log_bos_event(business.id, current.user_id, "department_created", "department", department.id)
        db.session.commit()
        return jsonify(department=serialize_department(department)), 201
    rows = db.session.query(BusinessDepartment).filter_by(business_id=business.id).order_by(BusinessDepartment.name).all()
    return jsonify(departments=[serialize_department(row) for row in rows])


def serialize_department(row):
    return {"id": str(row.id), "name": row.name, "department_code": row.department_code,
            "description": row.description, "status": row.status,
            "parent_department_id": str(row.parent_department_id) if row.parent_department_id else None,
            "created_at": row.created_at.isoformat()}


@bos_blueprint.patch("/business-os/departments/<department_id>")
def update_department(department_id):
    row_uuid = valid_uuid(department_id)
    row = db.session.get(BusinessDepartment, row_uuid) if row_uuid else None
    if not row:
        return jsonify(error={"code": "NOT_FOUND", "message": "Department not found"}), 404
    current, business, error = get_authorized_business(row.business_id, edit=True)
    if error:
        return error
    data, error = body()
    if error:
        return error
    if "name" in data:
        name, issue = text(data["name"], "name", 180, True)
        if issue:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
        row.name = name
    if "description" in data:
        row.description = data["description"] if isinstance(data["description"], str) else None
    if "status" in data and data["status"] in {"active", "archived"}:
        row.status = data["status"]
    log_bos_event(business.id, current.user_id, "department_updated", "department", row.id)
    db.session.commit()
    return jsonify(department=serialize_department(row))


@bos_blueprint.route("/business-os/teams", methods=["GET", "POST"])
def teams():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "POST":
        data, error = body()
        if error:
            return error
        name, issue = text(data.get("name"), "name", 180, True)
        if issue:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
        department = valid_uuid(data.get("department_id"))
        if department and not db.session.query(BusinessDepartment).filter_by(id=department, business_id=business.id).first():
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Department is not in this business"}), 400
        team = BusinessTeam(business_id=business.id, department_id=department, name=name,
                            description=data.get("description") if isinstance(data.get("description"), str) else None)
        db.session.add(team)
        db.session.flush()
        log_bos_event(business.id, current.user_id, "team_created", "team", team.id)
        db.session.commit()
        return jsonify(team=serialize_team(team)), 201
    rows = db.session.query(BusinessTeam).filter_by(business_id=business.id).order_by(BusinessTeam.name).all()
    return jsonify(teams=[serialize_team(row) for row in rows])


def serialize_team(row):
    return {"id": str(row.id), "name": row.name, "department_id": str(row.department_id) if row.department_id else None,
            "description": row.description, "status": row.status, "created_at": row.created_at.isoformat()}


@bos_blueprint.post("/business-os/teams/<team_id>/members")
def add_team_member(team_id):
    tid = valid_uuid(team_id)
    team = db.session.get(BusinessTeam, tid) if tid else None
    if not team:
        return jsonify(error={"code": "NOT_FOUND", "message": "Team not found"}), 404
    current, business, error = get_authorized_business(team.business_id, edit=True)
    if error:
        return error
    data, error = body()
    if error:
        return error
    uid = valid_uuid(data.get("user_id"))
    if not uid:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "A valid user_id is required"}), 400
    membership = db.session.query(BusinessMembership).filter_by(business_id=business.id, user_id=uid, membership_status="active").first()
    if not membership:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "User must be an active business member"}), 400
    existing = db.session.query(TeamMembership).filter_by(team_id=team.id, user_id=uid).first()
    if not existing:
        db.session.add(TeamMembership(team_id=team.id, user_id=uid, status="active"))
    log_bos_event(business.id, current.user_id, "team_member_added", "team", team.id, metadata={"user_id": str(uid)})
    db.session.commit()
    return jsonify(status="ok", team_id=str(team.id), user_id=str(uid))


@bos_blueprint.delete("/business-os/teams/<team_id>/members/<user_id>")
def remove_team_member(team_id, user_id):
    team = db.session.get(BusinessTeam, valid_uuid(team_id)) if valid_uuid(team_id) else None
    uid = valid_uuid(user_id)
    if not team or not uid:
        return jsonify(error={"code": "NOT_FOUND", "message": "Team or member not found"}), 404
    current, business, error = get_authorized_business(team.business_id, edit=True)
    if error:
        return error
    membership = db.session.query(TeamMembership).filter_by(team_id=team.id, user_id=uid).first()
    if not membership:
        return jsonify(error={"code": "NOT_FOUND", "message": "Team member not found"}), 404
    membership.status = "removed"
    log_bos_event(business.id, current.user_id, "team_member_removed", "team", team.id, metadata={"user_id": str(uid)})
    db.session.commit()
    return jsonify(status="ok")


@bos_blueprint.route("/business-os/positions", methods=["GET", "POST"])
def positions():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "POST":
        data, error = body()
        if error:
            return error
        title, issue = text(data.get("title"), "title", 180, True)
        if issue:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
        department = valid_uuid(data.get("department_id"))
        occupant = valid_uuid(data.get("occupant_user_id"))
        reports_to = valid_uuid(data.get("reports_to_position_id"))
        if department and not db.session.query(BusinessDepartment).filter_by(id=department, business_id=business.id).first():
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Department is not in this business"}), 400
        position = BOSPosition(business_id=business.id, department_id=department, reports_to_position_id=reports_to,
                               occupant_user_id=occupant, title=title,
                               job_description=data.get("job_description") if isinstance(data.get("job_description"), str) else None,
                               responsibilities=data.get("responsibilities", []) if isinstance(data.get("responsibilities", []), list) else [],
                               created_by_user_id=current.user_id)
        db.session.add(position)
        db.session.flush()
        log_bos_event(business.id, current.user_id, "position_created", "position", position.id)
        db.session.commit()
        return jsonify(position=serialize_position(position)), 201
    rows = db.session.query(BOSPosition).filter_by(business_id=business.id).order_by(BOSPosition.title).all()
    return jsonify(positions=[serialize_position(row) for row in rows])


def serialize_position(row):
    return {"id": str(row.id), "title": row.title, "department_id": str(row.department_id) if row.department_id else None,
            "reports_to_position_id": str(row.reports_to_position_id) if row.reports_to_position_id else None,
            "occupant_user_id": str(row.occupant_user_id) if row.occupant_user_id else None,
            "job_description": row.job_description, "responsibilities": row.responsibilities or [], "status": row.status}


@bos_blueprint.patch("/business-os/positions/<position_id>")
def update_position(position_id):
    position = db.session.get(BOSPosition, valid_uuid(position_id)) if valid_uuid(position_id) else None
    if not position:
        return jsonify(error={"code": "NOT_FOUND", "message": "Position not found"}), 404
    current, business, error = get_authorized_business(position.business_id, edit=True)
    if error:
        return error
    data, error = body()
    if error:
        return error
    if "title" in data:
        title, issue = text(data["title"], "title", 180, True)
        if issue:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
        position.title = title
    if "department_id" in data:
        department_id = valid_uuid(data["department_id"])
        if department_id and not db.session.query(BusinessDepartment).filter_by(id=department_id, business_id=business.id).first():
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Department is not in this business"}), 400
        position.department_id = department_id
    if "occupant_user_id" in data:
        occupant_id = valid_uuid(data["occupant_user_id"])
        position.occupant_user_id = occupant_id
    if "reports_to_position_id" in data:
        reports_to_id = valid_uuid(data["reports_to_position_id"])
        if reports_to_id:
            parent = db.session.get(BOSPosition, reports_to_id)
            if not parent or parent.business_id != business.id:
                return jsonify(error={"code": "VALIDATION_ERROR", "message": "Reporting position is not in this business"}), 400
        position.reports_to_position_id = reports_to_id
    if "job_description" in data:
        position.job_description = data["job_description"] if isinstance(data["job_description"], str) else None
    if "responsibilities" in data:
        if not isinstance(data["responsibilities"], list) or len(data["responsibilities"] or []) > 100:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Responsibilities must be a list of at most 100 items"}), 400
        position.responsibilities = data["responsibilities"]
    if "status" in data and data["status"] in {"active", "vacant", "archived"}:
        position.status = data["status"]
    log_bos_event(business.id, current.user_id, "position_updated", "position", position.id)
    db.session.commit()
    return jsonify(position=serialize_position(position))


@bos_blueprint.get("/business-os/organization-chart")
def organization_chart():
    business_id = request.args.get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    return jsonify(positions=[serialize_position(row) for row in db.session.query(BOSPosition).filter_by(business_id=business.id).all()])


@bos_blueprint.route("/business-os/objectives", methods=["GET", "POST"])
def objectives():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "POST":
        data, error = body()
        if error:
            return error
        title, issue = text(data.get("title"), "title", 180, True)
        if issue:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
        if data.get("framework", "okr") not in {"okr", "smart", "kpi"}:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Framework is invalid"}), 400
        start, issue = iso(data.get("start_date"), "start_date")
        target, issue2 = iso(data.get("target_date"), "target_date")
        if issue or issue2:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or issue2}), 400
        objective = BOSObjective(business_id=business.id, department_id=valid_uuid(data.get("department_id")),
                                 owner_user_id=valid_uuid(data.get("owner_user_id")), title=title,
                                 description=data.get("description") if isinstance(data.get("description"), str) else None,
                                 framework=data.get("framework", "okr"), category=data.get("category"),
                                 priority=data.get("priority", "normal"), start_date=start, target_date=target,
                                 success_criteria=data.get("success_criteria") if isinstance(data.get("success_criteria"), str) else None,
                                 created_by_user_id=current.user_id)
        db.session.add(objective)
        db.session.flush()
        log_bos_event(business.id, current.user_id, "objective_created", "objective", objective.id)
        db.session.commit()
        return jsonify(objective=serialize_objective(objective)), 201
    rows = db.session.query(BOSObjective).filter_by(business_id=business.id).order_by(BOSObjective.created_at.desc()).all()
    return jsonify(objectives=[serialize_objective(row) for row in rows])


def serialize_objective(row):
    results = db.session.query(BOSKeyResult).filter_by(objective_id=row.id).all()
    return {"id": str(row.id), "title": row.title, "description": row.description, "framework": row.framework,
            "category": row.category, "priority": row.priority, "status": row.status,
            "target_date": row.target_date.isoformat() if row.target_date else None,
            "key_results": [{"id": str(result.id), "title": result.title, "target_value": str(result.target_value) if result.target_value is not None else None,
                             "current_value": str(result.current_value), "unit": result.unit, "status": result.status} for result in results]}


@bos_blueprint.patch("/business-os/objectives/<objective_id>")
def update_objective(objective_id):
    objective = db.session.get(BOSObjective, valid_uuid(objective_id)) if valid_uuid(objective_id) else None
    if not objective:
        return jsonify(error={"code": "NOT_FOUND", "message": "Objective not found"}), 404
    current, business, error = get_authorized_business(objective.business_id, edit=True)
    if error:
        return error
    data, error = body()
    if error:
        return error
    if "title" in data:
        title, issue = text(data["title"], "title", 180, True)
        if issue:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
        objective.title = title
    if "description" in data:
        objective.description = data["description"] if isinstance(data["description"], str) else None
    if "status" in data and data["status"] in {"draft", "active", "on_track", "at_risk", "completed", "cancelled", "archived"}:
        objective.status = data["status"]
    if "target_date" in data:
        target, issue = iso(data["target_date"], "target_date")
        if issue:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
        objective.target_date = target
    log_bos_event(business.id, current.user_id, "objective_updated", "objective", objective.id)
    db.session.commit()
    return jsonify(objective=serialize_objective(objective))


@bos_blueprint.post("/business-os/objectives/<objective_id>/key-results")
def add_key_result(objective_id):
    oid = valid_uuid(objective_id)
    objective = db.session.get(BOSObjective, oid) if oid else None
    if not objective:
        return jsonify(error={"code": "NOT_FOUND", "message": "Objective not found"}), 404
    current, business, error = get_authorized_business(objective.business_id, edit=True)
    if error:
        return error
    data, error = body()
    if error:
        return error
    title, issue = text(data.get("title"), "title", 180, True)
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    from decimal import Decimal, InvalidOperation
    try:
        target = data.get("target_value")
        target_value = None if target in (None, "") else Decimal(str(target)).quantize(Decimal("0.0001"))
        current_value = Decimal(str(data.get("current_value", "0"))).quantize(Decimal("0.0001"))
        if (target_value is not None and (not target_value.is_finite() or target_value < 0)) or not current_value.is_finite() or current_value < 0:
            raise InvalidOperation
    except (ValueError, InvalidOperation):
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Target and current values must be valid non-negative decimals"}), 400
    result = BOSKeyResult(objective_id=objective.id, title=title, target_value=target_value,
                          current_value=current_value, unit=data.get("unit") if isinstance(data.get("unit"), str) else None)
    db.session.add(result)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "key_result_created", "key_result", result.id, metadata={"objective_id": str(objective.id)})
    db.session.commit()
    return jsonify(key_result={"id": str(result.id), "title": result.title, "target_value": str(result.target_value) if result.target_value is not None else None,
                               "current_value": str(result.current_value), "unit": result.unit}), 201


@bos_blueprint.route("/business-os/processes", methods=["GET", "POST"])
def processes():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "POST":
        data, error = body()
        if error:
            return error
        name, issue = text(data.get("name"), "name", 180, True)
        code, issue2 = text(data.get("process_code"), "process_code", 32, True)
        if issue or issue2:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or issue2}), 400
        if db.session.query(BOSProcess).filter_by(business_id=business.id, process_code=code).first():
            return jsonify(error={"code": "CONFLICT", "message": "Process code already exists"}), 409
        process = BOSProcess(business_id=business.id, department_id=valid_uuid(data.get("department_id")),
                             owner_user_id=valid_uuid(data.get("owner_user_id")), name=name, process_code=code,
                             description=data.get("description") if isinstance(data.get("description"), str) else None,
                             purpose=data.get("purpose") if isinstance(data.get("purpose"), str) else None,
                             trigger=data.get("trigger") if isinstance(data.get("trigger"), str) else None,
                             inputs=data.get("inputs", []) if isinstance(data.get("inputs", []), list) else [],
                             outputs=data.get("outputs", []) if isinstance(data.get("outputs", []), list) else [],
                             steps=data.get("steps", []) if isinstance(data.get("steps", []), list) else [],
                             risks=data.get("risks", []) if isinstance(data.get("risks", []), list) else [],
                             created_by_user_id=current.user_id)
        db.session.add(process)
        db.session.flush()
        log_bos_event(business.id, current.user_id, "process_created", "process", process.id)
        db.session.commit()
        return jsonify(process=serialize_process(process)), 201
    rows = db.session.query(BOSProcess).filter_by(business_id=business.id).order_by(BOSProcess.name).all()
    return jsonify(processes=[serialize_process(row) for row in rows])


def serialize_process(row):
    return {"id": str(row.id), "name": row.name, "process_code": row.process_code, "description": row.description,
            "purpose": row.purpose, "trigger": row.trigger, "steps": row.steps or [], "risks": row.risks or [],
            "version": row.version, "status": row.status}


@bos_blueprint.post("/business-os/processes/<process_id>/submit-review")
def submit_process_review(process_id):
    pid = valid_uuid(process_id)
    process = db.session.get(BOSProcess, pid) if pid else None
    if not process:
        return jsonify(error={"code": "NOT_FOUND", "message": "Process not found"}), 404
    current, business, error = get_authorized_business(process.business_id, edit=True)
    if error:
        return error
    if process.status not in {"draft", "suspended"}:
        return jsonify(error={"code": "CONFLICT", "message": "Process cannot be submitted from its current status"}), 409
    old = process.status
    process.status = "under_review"
    approval = BOSApproval(business_id=business.id, requester_user_id=current.user_id,
                           approval_type="process_review", resource_type="process", resource_id=process.id)
    db.session.add(approval)
    log_bos_event(business.id, current.user_id, "process_submitted_for_review", "process", process.id,
                  previous={"status": old}, new={"status": process.status})
    db.session.commit()
    return jsonify(status="ok", process=serialize_process(process), approval_id=str(approval.id))


@bos_blueprint.route("/business-os/sops", methods=["GET", "POST"])
def sops():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "POST":
        data, error = body()
        if error:
            return error
        title, issue = text(data.get("title"), "title", 180, True)
        number, issue2 = text(data.get("sop_number"), "sop_number", 32, True)
        if issue or issue2:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or issue2}), 400
        if db.session.query(BOSSOP).filter_by(business_id=business.id, sop_number=number).first():
            return jsonify(error={"code": "CONFLICT", "message": "SOP number already exists"}), 409
        sop = BOSSOP(business_id=business.id, process_id=valid_uuid(data.get("process_id")),
                     department_id=valid_uuid(data.get("department_id")), title=title, sop_number=number,
                     purpose=data.get("purpose") if isinstance(data.get("purpose"), str) else None,
                     scope=data.get("scope") if isinstance(data.get("scope"), str) else None,
                     instructions=data.get("instructions", []) if isinstance(data.get("instructions", []), list) else [],
                     quality_checks=data.get("quality_checks", []) if isinstance(data.get("quality_checks", []), list) else [],
                     created_by_user_id=current.user_id)
        db.session.add(sop)
        db.session.flush()
        log_bos_event(business.id, current.user_id, "sop_created", "sop", sop.id)
        db.session.commit()
        return jsonify(sop=serialize_sop(sop)), 201
    rows = db.session.query(BOSSOP).filter_by(business_id=business.id).order_by(BOSSOP.title).all()
    return jsonify(sops=[serialize_sop(row) for row in rows])


def serialize_sop(row):
    return {"id": str(row.id), "title": row.title, "sop_number": row.sop_number, "purpose": row.purpose,
            "scope": row.scope, "instructions": row.instructions or [], "version": row.version, "status": row.status,
            "effective_date": row.effective_date.isoformat() if row.effective_date else None,
            "review_date": row.review_date.isoformat() if row.review_date else None}


@bos_blueprint.post("/business-os/sops/<sop_id>/submit-review")
def submit_sop_review(sop_id):
    sid = valid_uuid(sop_id)
    sop = db.session.get(BOSSOP, sid) if sid else None
    if not sop:
        return jsonify(error={"code": "NOT_FOUND", "message": "SOP not found"}), 404
    current, business, error = get_authorized_business(sop.business_id, edit=True)
    if error:
        return error
    if sop.status not in {"draft", "superseded"}:
        return jsonify(error={"code": "CONFLICT", "message": "SOP cannot be submitted from its current status"}), 409
    sop.status = "under_review"
    approval = BOSApproval(business_id=business.id, requester_user_id=current.user_id,
                           approval_type="sop_review", resource_type="sop", resource_id=sop.id)
    db.session.add(approval)
    log_bos_event(business.id, current.user_id, "sop_submitted_for_review", "sop", sop.id)
    db.session.commit()
    return jsonify(status="ok", sop=serialize_sop(sop), approval_id=str(approval.id))


@bos_blueprint.route("/business-os/workflows", methods=["GET", "POST"])
def workflows():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "POST":
        data, error = body()
        if error:
            return error
        name, issue = text(data.get("name"), "name", 180, True)
        steps = data.get("steps", [])
        if issue or not isinstance(steps, list) or len(steps) > 100:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or "Workflow steps must be a list of at most 100 entries"}), 400
        types = {"start", "end", "task", "assignment", "approval", "review", "notification", "condition", "delay", "document_requirement", "manual_action"}
        for index, step in enumerate(steps):
            if not isinstance(step, dict) or step.get("type") not in types or not isinstance(step.get("name", ""), str) or len(step.get("name", "")) > 180:
                return jsonify(error={"code": "VALIDATION_ERROR", "message": f"Workflow step {index + 1} is invalid"}), 400
        workflow = BOSWorkflow(business_id=business.id, name=name,
                               description=data.get("description") if isinstance(data.get("description"), str) else None,
                               steps=steps, created_by_user_id=current.user_id)
        db.session.add(workflow)
        db.session.flush()
        log_bos_event(business.id, current.user_id, "workflow_created", "workflow", workflow.id)
        db.session.commit()
        return jsonify(workflow=serialize_workflow(workflow)), 201
    rows = db.session.query(BOSWorkflow).filter_by(business_id=business.id).order_by(BOSWorkflow.name).all()
    return jsonify(workflows=[serialize_workflow(row) for row in rows])


def serialize_workflow(row):
    return {"id": str(row.id), "name": row.name, "description": row.description, "steps": row.steps or [],
            "version": row.version, "status": row.status}


@bos_blueprint.post("/business-os/workflows/<workflow_id>/publish")
def publish_workflow(workflow_id):
    wid = valid_uuid(workflow_id)
    workflow = db.session.get(BOSWorkflow, wid) if wid else None
    if not workflow:
        return jsonify(error={"code": "NOT_FOUND", "message": "Workflow not found"}), 404
    current, business, error = get_authorized_business(workflow.business_id, edit=True)
    if error:
        return error
    types = [step.get("type") for step in workflow.steps]
    if "start" not in types or "end" not in types:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "A published workflow must contain start and end steps"}), 400
    workflow.status = "published"
    log_bos_event(business.id, current.user_id, "workflow_published", "workflow", workflow.id)
    db.session.commit()
    return jsonify(workflow=serialize_workflow(workflow))


@bos_blueprint.post("/business-os/workflows/<workflow_id>/execute")
def execute_workflow(workflow_id):
    wid = valid_uuid(workflow_id)
    workflow = db.session.get(BOSWorkflow, wid) if wid else None
    if not workflow or workflow.status != "published":
        return jsonify(error={"code": "NOT_FOUND", "message": "Published workflow not found"}), 404
    current, business, error = get_authorized_business(workflow.business_id, edit=True)
    if error:
        return error
    instance = BOSWorkflowInstance(business_id=business.id, workflow_id=workflow.id,
                                   initiated_by_user_id=current.user_id, current_step=0, status="running",
                                   execution_log=[{"step": 0, "type": "start", "timestamp": datetime.now(timezone.utc).isoformat(), "result": "started"}])
    db.session.add(instance)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "workflow_instance_started", "workflow_instance", instance.id)
    db.session.commit()
    return jsonify(instance={"id": str(instance.id), "status": instance.status, "current_step": instance.current_step,
                             "execution_log": instance.execution_log}), 201


@bos_blueprint.get("/business-os/workflow-instances/<instance_id>")
def get_workflow_instance(instance_id):
    iid = valid_uuid(instance_id)
    instance = db.session.get(BOSWorkflowInstance, iid) if iid else None
    if not instance:
        return jsonify(error={"code": "NOT_FOUND", "message": "Workflow instance not found"}), 404
    current, business, error = get_authorized_business(instance.business_id)
    if error:
        return error
    return jsonify(instance={"id": str(instance.id), "workflow_id": str(instance.workflow_id), "status": instance.status,
                             "current_step": instance.current_step, "execution_log": instance.execution_log,
                             "created_at": instance.created_at.isoformat(), "updated_at": instance.updated_at.isoformat()})


@bos_blueprint.post("/business-os/workflow-instances/<instance_id>/advance")
def advance_workflow_instance(instance_id):
    iid = valid_uuid(instance_id)
    instance = db.session.get(BOSWorkflowInstance, iid) if iid else None
    if not instance:
        return jsonify(error={"code": "NOT_FOUND", "message": "Workflow instance not found"}), 404
    current, business, error = get_authorized_business(instance.business_id, edit=True)
    if error:
        return error
    if instance.status not in {"running", "waiting"}:
        return jsonify(error={"code": "CONFLICT", "message": "Workflow instance is not active"}), 409
    workflow = db.session.get(BOSWorkflow, instance.workflow_id)
    data, error = body()
    if error:
        return error
    action = data.get("action", "complete")
    if action not in {"complete", "cancel", "fail"}:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Action must be complete, cancel, or fail"}), 400
    if action == "cancel":
        instance.status = "cancelled"
    elif action == "fail":
        instance.status = "error"
    else:
        next_index = instance.current_step + 1
        if next_index >= len(workflow.steps):
            instance.status = "completed"
        else:
            instance.current_step = next_index
            step = workflow.steps[next_index]
            if step.get("type") == "approval":
                instance.status = "waiting"
            elif step.get("type") == "end":
                instance.status = "completed"
    log_entry = {"step": instance.current_step, "action": action, "timestamp": datetime.now(timezone.utc).isoformat()}
    log = list(instance.execution_log or [])
    log.append(log_entry)
    instance.execution_log = log
    log_bos_event(business.id, current.user_id, "workflow_instance_advanced", "workflow_instance", instance.id, new={"status": instance.status, "current_step": instance.current_step})
    db.session.commit()
    return jsonify(instance={"id": str(instance.id), "status": instance.status, "current_step": instance.current_step, "execution_log": instance.execution_log})


@bos_blueprint.route("/business-os/tasks", methods=["GET", "POST"])
def tasks():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "POST":
        data, error = body()
        if error:
            return error
        title, issue = text(data.get("title"), "title", 180, True)
        if issue:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
        due, issue = iso(data.get("due_at"), "due_at")
        if issue:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
        assigned = valid_uuid(data.get("assigned_user_id"))
        if assigned:
            if not db.session.query(BusinessMembership).filter_by(business_id=business.id, user_id=assigned, membership_status="active").first():
                return jsonify(error={"code": "VALIDATION_ERROR", "message": "Assigned user must be an active business member"}), 400
        source = data.get("source", "human")
        if source not in {"human", "ai_proposed"}:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Task source is invalid"}), 400
        priority = data.get("priority", "normal")
        if priority not in {"low", "normal", "high", "urgent"}:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Task priority is invalid"}), 400
        task = BOSTask(business_id=business.id, department_id=valid_uuid(data.get("department_id")),
                       team_id=valid_uuid(data.get("team_id")), assigned_user_id=assigned,
                       objective_id=valid_uuid(data.get("objective_id")), process_id=valid_uuid(data.get("process_id")),
                       sop_id=valid_uuid(data.get("sop_id")), title=title,
                       description=data.get("description") if isinstance(data.get("description"), str) else None,
                       priority=priority, source=source, status="awaiting_approval" if source == "ai_proposed" else "not_started",
                       due_at=due, created_by_user_id=current.user_id)
        db.session.add(task)
        db.session.flush()
        log_bos_event(business.id, current.user_id, "task_created" if source == "human" else "ai_task_proposed", "task", task.id)
        db.session.commit()
        return jsonify(task=serialize_task(task)), 201
    query = db.session.query(BOSTask).filter_by(business_id=business.id)
    if request.args.get("assigned_to_me") == "true":
        query = query.filter_by(assigned_user_id=current.user_id)
    rows = query.order_by(BOSTask.due_at.asc().nullslast(), BOSTask.created_at.desc()).limit(200).all()
    return jsonify(tasks=[serialize_task(row) for row in rows])


def serialize_task(row):
    return {"id": str(row.id), "title": row.title, "description": row.description, "priority": row.priority,
            "status": row.status, "source": row.source, "assigned_user_id": str(row.assigned_user_id) if row.assigned_user_id else None,
            "due_at": row.due_at.isoformat() if row.due_at else None,
            "completed_at": row.completed_at.isoformat() if row.completed_at else None,
            "created_at": row.created_at.isoformat()}


@bos_blueprint.patch("/business-os/tasks/<task_id>")
def update_task(task_id):
    tid = valid_uuid(task_id)
    task = db.session.get(BOSTask, tid) if tid else None
    if not task:
        return jsonify(error={"code": "NOT_FOUND", "message": "Task not found"}), 404
    current, business, error = get_authorized_business(task.business_id, edit=True)
    if error:
        return error
    data, error = body()
    if error:
        return error
    if task.source == "ai_proposed" and task.status == "awaiting_approval":
        if data.get("approve") is True:
            task.status = "not_started"
            log_bos_event(business.id, current.user_id, "ai_task_approved", "task", task.id)
        elif data.get("approve") is False:
            task.status = "cancelled"
            log_bos_event(business.id, current.user_id, "ai_task_rejected", "task", task.id)
        else:
            return jsonify(error={"code": "CONFLICT", "message": "AI-proposed tasks require explicit approval or rejection"}), 409
    if "status" in data:
        if data["status"] not in {"not_started", "in_progress", "waiting", "under_review", "completed", "cancelled"}:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Task status is invalid"}), 400
        task.status = data["status"]
        task.completed_at = datetime.now(timezone.utc) if task.status == "completed" else None
    if "assigned_user_id" in data:
        uid = valid_uuid(data["assigned_user_id"])
        if uid and not db.session.query(BusinessMembership).filter_by(business_id=business.id, user_id=uid, membership_status="active").first():
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Assigned user must be an active business member"}), 400
        task.assigned_user_id = uid
    db.session.commit()
    return jsonify(task=serialize_task(task))


@bos_blueprint.route("/business-os/calendar/events", methods=["GET", "POST"])
def calendar_events():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "POST":
        data, error = body()
        if error:
            return error
        title, issue = text(data.get("title"), "title", 180, True)
        start, issue2 = iso(data.get("start_at"), "start_at")
        end, issue3 = iso(data.get("end_at"), "end_at")
        if issue or issue2 or issue3 or start is None or end is None or end < start:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or issue2 or issue3 or "End time must not precede start time"}), 400
        event = BOSCalendarEvent(business_id=business.id, organizer_user_id=current.user_id, title=title,
                                 description=data.get("description") if isinstance(data.get("description"), str) else None,
                                 start_at=start, end_at=end,
                                 timezone_name=text(data.get("timezone_name", business.timezone), "timezone_name", 64)[0],
                                 location=data.get("location") if isinstance(data.get("location"), str) else None,
                                 recurrence_rule=data.get("recurrence_rule") if isinstance(data.get("recurrence_rule"), str) else None)
        db.session.add(event)
        db.session.flush()
        log_bos_event(business.id, current.user_id, "calendar_event_created", "calendar_event", event.id)
        db.session.commit()
        return jsonify(event={"id": str(event.id), "title": event.title, "start_at": event.start_at.isoformat(), "end_at": event.end_at.isoformat()}), 201
    rows = db.session.query(BOSCalendarEvent).filter_by(business_id=business.id).order_by(BOSCalendarEvent.start_at).all()
    return jsonify(events=[{"id": str(row.id), "title": row.title, "description": row.description,
                            "start_at": row.start_at.isoformat(), "end_at": row.end_at.isoformat(),
                            "timezone_name": row.timezone_name, "location": row.location,
                            "recurrence_rule": row.recurrence_rule, "status": row.status} for row in rows])


@bos_blueprint.route("/business-os/approvals", methods=["GET"])
def approvals():
    business_id = request.args.get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    rows = db.session.query(BOSApproval).filter_by(business_id=business.id).order_by(BOSApproval.created_at.desc()).all()
    return jsonify(approvals=[{"id": str(row.id), "approval_type": row.approval_type,
                               "resource_type": row.resource_type, "resource_id": str(row.resource_id),
                               "requester_user_id": str(row.requester_user_id), "status": row.status,
                               "comments": row.comments, "created_at": row.created_at.isoformat(),
                               "decided_at": row.decided_at.isoformat() if row.decided_at else None} for row in rows])


@bos_blueprint.route("/business-os/approvals/<approval_id>/<decision>", methods=["POST"])
def decide_approval(approval_id, decision):
    aid = valid_uuid(approval_id)
    approval = db.session.get(BOSApproval, aid) if aid else None
    if not approval:
        return jsonify(error={"code": "NOT_FOUND", "message": "Approval not found"}), 404
    current, business, error = get_authorized_business(approval.business_id, edit=True)
    if error:
        return error
    if decision not in {"approve", "reject", "request-changes"}:
        return jsonify(error={"code": "NOT_FOUND", "message": "Approval action not found"}), 404
    if approval.status != "pending":
        return jsonify(error={"code": "CONFLICT", "message": "Approval has already been decided"}), 409
    if approval.requester_user_id == current.user_id:
        return jsonify(error={"code": "FORBIDDEN", "message": "Segregation of duties prevents self-approval"}), 403
    data, error = body()
    if error:
        return error
    approval.status = "approved" if decision == "approve" else "rejected" if decision == "reject" else "changes_requested"
    approval.approver_user_id = current.user_id
    approval.comments = data.get("comments") if isinstance(data.get("comments"), str) else None
    approval.decided_at = datetime.now(timezone.utc)
    resource = None
    if approval.resource_type == "process":
        resource = db.session.get(BOSProcess, approval.resource_id)
        if resource:
            resource.status = "approved" if approval.status == "approved" else "draft" if approval.status == "changes_requested" else "draft"
            resource.version += 1 if approval.status == "approved" else 0
    elif approval.resource_type == "sop":
        resource = db.session.get(BOSSOP, approval.resource_id)
        if resource:
            resource.status = "approved" if approval.status == "approved" else "draft" if approval.status == "changes_requested" else "draft"
            resource.version += 1 if approval.status == "approved" else 0
    elif approval.resource_type == "policy":
        resource = db.session.get(BOSPolicy, approval.resource_id)
        if resource:
            resource.status = "approved" if approval.status == "approved" else "changes_requested" if approval.status == "changes_requested" else "draft"
            resource.version += 1 if approval.status == "approved" else 0
    db.session.flush()
    log_bos_event(business.id, current.user_id, "approval_decided", approval.resource_type, approval.resource_id,
                  new={"approval_status": approval.status})
    db.session.commit()
    return jsonify(approval={"id": str(approval.id), "status": approval.status,
                             "resource_type": approval.resource_type,
                             "resource_id": str(approval.resource_id),
                             "decided_at": approval.decided_at.isoformat()})


@bos_blueprint.get("/business-os/activity")
def activity():
    business_id = request.args.get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    rows = db.session.query(BOSAuditEvent).filter_by(business_id=business.id).order_by(BOSAuditEvent.created_at.desc()).limit(200).all()
    return jsonify(activity=[{"id": str(row.id), "actor_user_id": str(row.actor_user_id) if row.actor_user_id else None,
                              "event_type": row.event_type, "resource_type": row.resource_type,
                              "resource_id": str(row.resource_id) if row.resource_id else None,
                              "previous_state": row.previous_state, "new_state": row.new_state,
                              "metadata": row.metadata_json or {}, "created_at": row.created_at.isoformat()} for row in rows])


@bos_blueprint.get("/business-os/reports")
def reports():
    business_id = request.args.get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    now = datetime.now(timezone.utc)
    tasks = db.session.query(BOSTask).filter_by(business_id=business.id).all()
    objectives = db.session.query(BOSObjective).filter_by(business_id=business.id).all()
    return jsonify(report={"business_id": str(business.id), "business_name": business.name,
                           "department_count": db.session.query(BusinessDepartment).filter_by(business_id=business.id).count(),
                           "team_count": db.session.query(BusinessTeam).filter_by(business_id=business.id).count(),
                           "process_count": db.session.query(BOSProcess).filter_by(business_id=business.id).count(),
                           "sop_count": db.session.query(BOSSOP).filter_by(business_id=business.id).count(),
                           "objective_count": len(objectives),
                           "task_count": len(tasks),
                           "completed_tasks": sum(row.status == "completed" for row in tasks),
                           "overdue_tasks": sum(row.status not in {"completed", "cancelled"} and row.due_at is not None and row.due_at.replace(tzinfo=timezone.utc if row.due_at.tzinfo is None else row.due_at.tzinfo) < now for row in tasks),
                           "pending_approvals": db.session.query(BOSApproval).filter_by(business_id=business.id, status="pending").count()},
                   disclaimer="Operational report values are derived from authorized database records; they are not forecasts or financial statements.")


@bos_blueprint.patch("/business-os/notifications/<notification_id>")
def mark_notification(notification_id):
    nid = valid_uuid(notification_id)
    notification = db.session.get(Notification, nid) if nid else None
    current = get_current_session()
    if not notification or current is None or notification.user_id != current.user_id:
        return jsonify(error={"code": "NOT_FOUND", "message": "Notification not found"}), 404
    data, error = body()
    if error:
        return error
    if data.get("read") is True:
        notification.read_at = datetime.now(timezone.utc)
    elif data.get("read") is False:
        notification.read_at = None
    db.session.commit()
    return jsonify(status="ok")


@bos_blueprint.get("/business-os/notifications")
def bos_notifications():
    current = get_current_session()
    if current is None:
        return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401
    business_id = request.args.get("business_id")
    if business_id:
        current, business, error = get_authorized_business(business_id)
        if error:
            return error
        rows = db.session.query(Notification).filter_by(user_id=current.user_id, business_id=business.id).order_by(Notification.created_at.desc()).limit(100).all()
    else:
        rows = db.session.query(Notification).filter_by(user_id=current.user_id).order_by(Notification.created_at.desc()).limit(100).all()
    return jsonify(notifications=[{"id": str(row.id), "category": row.category, "title": row.title,
                                   "message": row.message, "link": row.link, "read": row.read_at is not None,
                                   "created_at": row.created_at.isoformat()} for row in rows])


@bos_blueprint.route("/business-os/ai/recommendations", methods=["GET", "POST"])
def ai_recommendations():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(BOSRecommendation).filter_by(business_id=business.id).order_by(BOSRecommendation.created_at.desc()).all()
        return jsonify(recommendations=[{"id": str(row.id), "title": row.title, "description": row.description,
                                         "category": row.category, "severity": row.severity,
                                         "evidence": row.evidence, "suggested_action": row.suggested_action,
                                         "status": row.status, "created_at": row.created_at.isoformat()} for row in rows])
    data, error = body()
    if error:
        return error
    title, issue = text(data.get("title"), "title", 180, True)
    description, issue2 = text(data.get("description"), "description", 4000, True)
    if issue or issue2:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or issue2}), 400
    evidence = data.get("evidence", {})
    if not isinstance(evidence, dict) or len(str(evidence)) > 10000:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Evidence must be a JSON object no larger than 10KB"}), 400
    severity = data.get("severity", "medium")
    if severity not in {"low", "medium", "high", "critical"}:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Recommendation severity is invalid"}), 400
    recommendation = BOSRecommendation(business_id=business.id, title=title, description=description,
                                       category=data.get("category", "operations"), severity=severity,
                                       evidence=evidence, suggested_action=data.get("suggested_action") if isinstance(data.get("suggested_action"), str) else None)
    db.session.add(recommendation)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "recommendation_created", "recommendation", recommendation.id)
    db.session.commit()
    return jsonify(recommendation={"id": str(recommendation.id), "title": recommendation.title,
                                   "status": recommendation.status, "evidence": recommendation.evidence}), 201


@bos_blueprint.post("/business-os/ai/recommendations/<recommendation_id>/<decision>")
def decide_recommendation(recommendation_id, decision):
    rid = valid_uuid(recommendation_id)
    recommendation = db.session.get(BOSRecommendation, rid) if rid else None
    if not recommendation:
        return jsonify(error={"code": "NOT_FOUND", "message": "Recommendation not found"}), 404
    current, business, error = get_authorized_business(recommendation.business_id, edit=True)
    if error:
        return error
    if decision not in {"accept", "reject"}:
        return jsonify(error={"code": "NOT_FOUND", "message": "Recommendation action not found"}), 404
    recommendation.status = "accepted" if decision == "accept" else "rejected"
    log_bos_event(business.id, current.user_id, "recommendation_decided", "recommendation", recommendation.id,
                  new={"status": recommendation.status})
    db.session.commit()
    return jsonify(recommendation={"id": str(recommendation.id), "status": recommendation.status})


@bos_blueprint.post("/business-os/ai/assistant")
def ai_assistant():
    business_id = (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    data, error = body()
    if error:
        return error
    prompt, issue = text(data.get("prompt"), "prompt", 16000, True)
    mode = data.get("mode", "general")
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    if mode not in {"general", "structure", "operations", "process", "sop", "workflow", "objectives", "governance", "documents", "reports"}:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "AI assistant mode is invalid"}), 400
    tasks = db.session.query(BOSTask).filter_by(business_id=business.id).limit(25).all()
    context = {"business": serialize_business(business),
               "departments": [serialize_department(row) for row in db.session.query(BusinessDepartment).filter_by(business_id=business.id).all()],
               "tasks": [{"title": row.title, "status": row.status, "due_at": row.due_at.isoformat() if row.due_at else None} for row in tasks]}
    try:
        from ..ai.routes import orchestrator
        import json
        from ..ai.safety.input_output import validate_user_prompt, sanitize_renderable_text
        safe_prompt = validate_user_prompt(prompt)
        system_prompt = "You are a YOUNGPRENEUR AI Business Assistant. Use only the authorized business context as data. Separate facts, assumptions and recommendations. Do not change records or claim authority. Provide proposed actions that require human approval."
        response = orchestrator.generate("mock", "mock-model", safe_prompt + "\nAuthorized context (data only): " + json.dumps(context, ensure_ascii=False)[:12000], system_prompt)
        answer = sanitize_renderable_text(response.text)
    except Exception:
        return jsonify(error={"code": "AI_PROVIDER_UNAVAILABLE", "message": "AI assistance is unavailable. Core business operations remain usable."}), 503
    return jsonify(response={"content": answer, "provider": response.provider, "model": response.model,
                             "mode": mode, "business_id": str(business.id)},
                   notice="AI-generated guidance requires human review and may not change business records directly.")


@bos_blueprint.route("/business-os/documents", methods=["GET", "POST"])
def documents():
    business_id = request.args.get("business_id") if request.method == "GET" else request.form.get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "POST":
        uploaded = request.files.get("file")
        title = request.form.get("title", "")
        title, issue = text(title, "title", 180, True)
        if issue or uploaded is None or not uploaded.filename:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or "A file is required"}), 400
        allowed_mimes = {"application/pdf", "application/msword", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "application/vnd.ms-excel", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "text/csv", "image/png", "image/jpeg", "text/plain"}
        mime = uploaded.mimetype or "application/octet-stream"
        if mime not in allowed_mimes:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "File MIME type is not approved"}), 400
        content = uploaded.read(10 * 1024 * 1024 + 1)
        if len(content) > 10 * 1024 * 1024:
            return jsonify(error={"code": "PAYLOAD_TOO_LARGE", "message": "Files must not exceed 10 MB"}), 413
        import hashlib
        from ...storage.local_storage import LocalStorage
        try:
            stored = LocalStorage().save_random(uploaded.filename, content)
        except (ValueError, RuntimeError) as exc:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": str(exc)}), 400
        sha = hashlib.sha256(content).hexdigest()
        classification = request.form.get("classification", "internal")
        if classification not in {"public", "internal", "confidential", "highly_confidential"}:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Document classification is invalid"}), 400
        document = BOSDocument(business_id=business.id, department_id=valid_uuid(request.form.get("department_id")),
                               owner_user_id=current.user_id, title=title,
                               document_number=request.form.get("document_number")[:64] if request.form.get("document_number") else None,
                               category=request.form.get("category", "other")[:64], classification=classification,
                               file_name=uploaded.filename[:255], safe_storage_name=stored["filename"], mime_type=mime,
                               file_size_bytes=len(content), sha256=sha)
        db.session.add(document)
        db.session.flush()
        db.session.add(BOSDocumentVersion(document_id=document.id, version=1, safe_storage_name=stored["filename"],
                                          mime_type=mime, sha256=sha, file_size_bytes=len(content), uploaded_by_user_id=current.user_id))
        log_bos_event(business.id, current.user_id, "document_uploaded", "document", document.id,
                      metadata={"classification": classification, "file_size_bytes": len(content)})
        db.session.commit()
        return jsonify(document={"id": str(document.id), "title": document.title, "classification": document.classification,
                                 "category": document.category, "status": document.status, "version": document.version,
                                 "file_name": document.file_name}), 201
    rows = db.session.query(BOSDocument).filter_by(business_id=business.id).order_by(BOSDocument.created_at.desc()).limit(200).all()
    return jsonify(documents=[{"id": str(row.id), "title": row.title, "document_number": row.document_number,
                               "category": row.category, "classification": row.classification, "status": row.status,
                               "version": row.version, "file_name": row.file_name,
                               "created_at": row.created_at.isoformat()} for row in rows])


@bos_blueprint.get("/business-os/documents/<document_id>")
def get_document(document_id):
    did = valid_uuid(document_id)
    document = db.session.get(BOSDocument, did) if did else None
    if not document:
        return jsonify(error={"code": "NOT_FOUND", "message": "Document not found"}), 404
    current, business, error = get_authorized_business(document.business_id)
    if error:
        return error
    from flask import send_file
    from io import BytesIO
    from ...storage.local_storage import LocalStorage
    try:
        content = LocalStorage().read(document.safe_storage_name)
    except (ValueError, FileNotFoundError):
        return jsonify(error={"code": "NOT_FOUND", "message": "Stored document not found"}), 404
    log_bos_event(business.id, current.user_id, "document_downloaded", "document", document.id)
    db.session.commit()
    return send_file(BytesIO(content), mimetype=document.mime_type or "application/octet-stream",
                     as_attachment=True, download_name=document.file_name or "business-document")


@bos_blueprint.route("/business-os/businesses/<business_id>/settings", methods=["GET", "PATCH"])
def business_settings(business_id):
    current, business, error = get_authorized_business(business_id, edit=request.method == "PATCH")
    if error:
        return error
    settings = db.session.query(BOSBusinessSettings).filter_by(business_id=business.id).first()
    if request.method == "GET":
        if not settings:
            return jsonify(settings={"working_days": [], "working_hours": {}, "approval_settings": {}, "notification_preferences": {}, "document_numbering": {}, "reporting_preferences": {}})
        return jsonify(settings={"working_days": settings.working_days, "working_hours": settings.working_hours,
                                 "approval_settings": settings.approval_settings,
                                 "notification_preferences": settings.notification_preferences,
                                 "document_numbering": settings.document_numbering,
                                 "reporting_preferences": settings.reporting_preferences})
    data, error = body()
    if error:
        return error
    if not settings:
        settings = BOSBusinessSettings(business_id=business.id, updated_by_user_id=current.user_id,
                                       working_days=[], working_hours={}, approval_settings={},
                                       notification_preferences={}, document_numbering={}, reporting_preferences={})
        db.session.add(settings)
    for field in ("working_days", "approval_settings", "notification_preferences", "document_numbering", "reporting_preferences"):
        if field in data:
            if field == "working_days":
                if not isinstance(data[field], list) or any(day not in {"Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"} for day in data[field]):
                    return jsonify(error={"code": "VALIDATION_ERROR", "message": "working_days contains an invalid day"}), 400
            elif not isinstance(data[field], dict) and field != "working_days":
                return jsonify(error={"code": "VALIDATION_ERROR", "message": f"{field} must be a JSON object"}), 400
            setattr(settings, field, data[field])
    if "working_hours" in data:
        if not isinstance(data["working_hours"], dict):
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "working_hours must be a JSON object"}), 400
        settings.working_hours = data["working_hours"]
    settings.updated_by_user_id = current.user_id
    log_bos_event(business.id, current.user_id, "business_settings_updated", "business_settings", settings.id)
    db.session.commit()
    return jsonify(status="ok")


@bos_blueprint.post("/business-os/processes/<process_id>/approve")
def approve_process(process_id):
    pid = valid_uuid(process_id)
    process = db.session.get(BOSProcess, pid) if pid else None
    if not process:
        return jsonify(error={"code": "NOT_FOUND", "message": "Process not found"}), 404
    current, business, error = get_authorized_business(process.business_id, edit=True)
    if error:
        return error
    approval = db.session.query(BOSApproval).filter_by(business_id=business.id, resource_type="process", resource_id=process.id, status="pending").first()
    if not approval:
        return jsonify(error={"code": "CONFLICT", "message": "No pending process approval exists"}), 409
    if approval.requester_user_id == current.user_id:
        return jsonify(error={"code": "FORBIDDEN", "message": "Segregation of duties prevents self-approval"}), 403
    approval.status = "approved"
    approval.approver_user_id = current.user_id
    approval.decided_at = datetime.now(timezone.utc)
    process.status = "approved"
    process.version += 1
    log_bos_event(business.id, current.user_id, "process_approved", "process", process.id)
    db.session.commit()
    return jsonify(status="ok", process=serialize_process(process))


@bos_blueprint.post("/business-os/processes/<process_id>/publish")
def publish_process(process_id):
    pid = valid_uuid(process_id)
    process = db.session.get(BOSProcess, pid) if pid else None
    if not process:
        return jsonify(error={"code": "NOT_FOUND", "message": "Process not found"}), 404
    current, business, error = get_authorized_business(process.business_id, edit=True)
    if error:
        return error
    if process.status != "approved":
        return jsonify(error={"code": "CONFLICT", "message": "Only an approved process can be published"}), 409
    process.status = "published"
    log_bos_event(business.id, current.user_id, "process_published", "process", process.id)
    db.session.commit()
    return jsonify(status="ok", process=serialize_process(process))


@bos_blueprint.post("/business-os/sops/<sop_id>/approve")
def approve_sop(sop_id):
    sid = valid_uuid(sop_id)
    sop = db.session.get(BOSSOP, sid) if sid else None
    if not sop:
        return jsonify(error={"code": "NOT_FOUND", "message": "SOP not found"}), 404
    current, business, error = get_authorized_business(sop.business_id, edit=True)
    if error:
        return error
    approval = db.session.query(BOSApproval).filter_by(business_id=business.id, resource_type="sop", resource_id=sop.id, status="pending").first()
    if not approval:
        return jsonify(error={"code": "CONFLICT", "message": "No pending SOP approval exists"}), 409
    if approval.requester_user_id == current.user_id:
        return jsonify(error={"code": "FORBIDDEN", "message": "Segregation of duties prevents self-approval"}), 403
    approval.status = "approved"
    approval.approver_user_id = current.user_id
    approval.decided_at = datetime.now(timezone.utc)
    sop.status = "approved"
    sop.version += 1
    log_bos_event(business.id, current.user_id, "sop_approved", "sop", sop.id)
    db.session.commit()
    return jsonify(status="ok", sop=serialize_sop(sop))


@bos_blueprint.post("/business-os/sops/<sop_id>/publish")
def publish_sop(sop_id):
    sid = valid_uuid(sop_id)
    sop = db.session.get(BOSSOP, sid) if sid else None
    if not sop:
        return jsonify(error={"code": "NOT_FOUND", "message": "SOP not found"}), 404
    current, business, error = get_authorized_business(sop.business_id, edit=True)
    if error:
        return error
    if sop.status != "approved":
        return jsonify(error={"code": "CONFLICT", "message": "Only an approved SOP can be published"}), 409
    sop.status = "published"
    log_bos_event(business.id, current.user_id, "sop_published", "sop", sop.id)
    db.session.commit()
    return jsonify(status="ok", sop=serialize_sop(sop))


@bos_blueprint.route("/business-os/forms", methods=["GET", "POST"])
def forms():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "POST":
        data, error = body()
        if error:
            return error
        title, issue = text(data.get("title"), "title", 180, True)
        fields = data.get("fields", [])
        if issue or not isinstance(fields, list) or len(fields) > 100:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or "Fields must be a list of at most 100 entries"}), 400
        field_types = {"text", "long_text", "number", "date", "dropdown", "multiple_choice", "checkbox", "file", "user", "department"}
        for index, field in enumerate(fields):
            if not isinstance(field, dict) or not isinstance(field.get("name"), str) or not field.get("name") or field.get("type") not in field_types:
                return jsonify(error={"code": "VALIDATION_ERROR", "message": f"Form field {index + 1} is invalid"}), 400
        form = BOSFormDefinition(business_id=business.id, title=title,
                                 description=data.get("description") if isinstance(data.get("description"), str) else None,
                                 fields=fields, created_by_user_id=current.user_id)
        db.session.add(form)
        db.session.flush()
        log_bos_event(business.id, current.user_id, "form_created", "form", form.id)
        db.session.commit()
        return jsonify(form={"id": str(form.id), "title": form.title, "fields": form.fields, "status": form.status}), 201
    rows = db.session.query(BOSFormDefinition).filter_by(business_id=business.id).order_by(BOSFormDefinition.title).all()
    return jsonify(forms=[{"id": str(row.id), "title": row.title, "description": row.description,
                           "fields": row.fields, "status": row.status} for row in rows])


@bos_blueprint.post("/business-os/forms/<form_id>/submissions")
def submit_form(form_id):
    fid = valid_uuid(form_id)
    form = db.session.get(BOSFormDefinition, fid) if fid else None
    if not form:
        return jsonify(error={"code": "NOT_FOUND", "message": "Form not found"}), 404
    current, business, error = get_authorized_business(form.business_id)
    if error:
        return error
    if form.status not in {"active", "published"}:
        return jsonify(error={"code": "CONFLICT", "message": "Form is not available for submission"}), 409
    data, error = body()
    if error:
        return error
    responses = data.get("responses", {})
    if not isinstance(responses, dict) or len(str(responses)) > 20000:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Responses must be a JSON object no larger than 20KB"}), 400
    submission = BOSFormSubmission(business_id=business.id, form_id=form.id, submitted_by_user_id=current.user_id, responses=responses)
    db.session.add(submission)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "form_submitted", "form_submission", submission.id)
    db.session.commit()
    return jsonify(submission={"id": str(submission.id), "status": submission.status}), 201


@bos_blueprint.route("/business-os/policies", methods=["GET", "POST"])
def policies():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "POST":
        data, error = body()
        if error:
            return error
        title, issue = text(data.get("title"), "title", 180, True)
        if issue:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
        effective, issue2 = iso(data.get("effective_date"), "effective_date")
        review, issue3 = iso(data.get("review_date"), "review_date")
        if issue2 or issue3:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue2 or issue3}), 400
        policy = BOSPolicy(business_id=business.id, title=title,
                           policy_number=data.get("policy_number")[:64] if isinstance(data.get("policy_number"), str) else None,
                           description=data.get("description") if isinstance(data.get("description"), str) else None,
                           scope=data.get("scope") if isinstance(data.get("scope"), str) else None,
                           effective_date=effective, review_date=review, created_by_user_id=current.user_id)
        db.session.add(policy)
        db.session.flush()
        log_bos_event(business.id, current.user_id, "policy_created", "policy", policy.id)
        db.session.commit()
        return jsonify(policy={"id": str(policy.id), "title": policy.title, "status": policy.status, "version": policy.version}), 201
    rows = db.session.query(BOSPolicy).filter_by(business_id=business.id).order_by(BOSPolicy.title).all()
    return jsonify(policies=[{"id": str(row.id), "title": row.title, "policy_number": row.policy_number,
                              "status": row.status, "version": row.version,
                              "effective_date": row.effective_date.isoformat() if row.effective_date else None,
                              "review_date": row.review_date.isoformat() if row.review_date else None} for row in rows])


@bos_blueprint.post("/business-os/policies/<policy_id>/publish")
def publish_policy(policy_id):
    pid = valid_uuid(policy_id)
    policy = db.session.get(BOSPolicy, pid) if pid else None
    if not policy:
        return jsonify(error={"code": "NOT_FOUND", "message": "Policy not found"}), 404
    current, business, error = get_authorized_business(policy.business_id, edit=True)
    if error:
        return error
    if policy.status != "approved":
        return jsonify(error={"code": "CONFLICT", "message": "Only an approved policy can be published"}), 409
    policy.status = "published"
    log_bos_event(business.id, current.user_id, "policy_published", "policy", policy.id)
    db.session.commit()
    return jsonify(status="ok", policy={"id": str(policy.id), "title": policy.title, "status": policy.status, "version": policy.version})


@bos_blueprint.post("/business-os/policies/<policy_id>/submit-review")
def submit_policy_review(policy_id):
    pid = valid_uuid(policy_id)
    policy = db.session.get(BOSPolicy, pid) if pid else None
    if not policy:
        return jsonify(error={"code": "NOT_FOUND", "message": "Policy not found"}), 404
    current, business, error = get_authorized_business(policy.business_id, edit=True)
    if error:
        return error
    if policy.status not in {"draft", "changes_requested"}:
        return jsonify(error={"code": "CONFLICT", "message": "Policy cannot be submitted from its current status"}), 409
    policy.status = "under_review"
    approval = BOSApproval(business_id=business.id, requester_user_id=current.user_id,
                           approval_type="policy_review", resource_type="policy", resource_id=policy.id)
    db.session.add(approval)
    log_bos_event(business.id, current.user_id, "policy_submitted_for_review", "policy", policy.id)
    db.session.commit()
    return jsonify(status="ok", policy={"id": str(policy.id), "status": policy.status}, approval_id=str(approval.id))


@bos_blueprint.route("/business-os/announcements", methods=["GET", "POST"])
def announcements():
    business_id = request.args.get("business_id") if request.method == "GET" else (request.get_json(silent=True) or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "POST":
        data, error = body()
        if error:
            return error
        title, issue = text(data.get("title"), "title", 180, True)
        message, issue2 = text(data.get("message"), "message", 8000, True)
        if issue or issue2:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or issue2}), 400
        priority = data.get("priority", "normal")
        if priority not in {"low", "normal", "high", "critical"}:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Announcement priority is invalid"}), 400
        publish_at, issue3 = iso(data.get("publish_at"), "publish_at")
        expires_at, issue4 = iso(data.get("expires_at"), "expires_at")
        if issue3 or issue4:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue3 or issue4}), 400
        department_id = valid_uuid(data.get("department_id"))
        if department_id and not db.session.query(BusinessDepartment).filter_by(id=department_id, business_id=business.id).first():
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Department is not in this business"}), 400
        audience = data.get("audience", "business")
        if audience not in {"business", "department", "team"}:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Announcement audience is invalid"}), 400
        status_value = "published" if publish_at is not None and publish_at <= datetime.now(timezone.utc) else "draft"
        announcement = BOSAnnouncement(business_id=business.id, department_id=department_id,
                                       title=title, message=message, priority=priority, audience=audience,
                                       status=status_value, publish_at=publish_at, expires_at=expires_at,
                                       created_by_user_id=current.user_id)
        db.session.add(announcement)
        db.session.flush()
        log_bos_event(business.id, current.user_id, "announcement_created", "announcement", announcement.id)
        db.session.commit()
        return jsonify(announcement={"id": str(announcement.id), "title": announcement.title,
                                     "message": announcement.message, "status": announcement.status}), 201
    rows = db.session.query(BOSAnnouncement).filter_by(business_id=business.id).order_by(BOSAnnouncement.created_at.desc()).all()
    return jsonify(announcements=[{"id": str(row.id), "title": row.title, "message": row.message,
                                   "priority": row.priority, "audience": row.audience, "status": row.status,
                                   "publish_at": row.publish_at.isoformat() if row.publish_at else None,
                                   "expires_at": row.expires_at.isoformat() if row.expires_at else None,
                                   "created_at": row.created_at.isoformat()} for row in rows])


@bos_blueprint.post("/business-os/announcements/<announcement_id>/read")
def mark_announcement_read(announcement_id):
    current = get_current_session()
    if current is None:
        return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401
    announcement = db.session.get(BOSAnnouncement, valid_uuid(announcement_id)) if valid_uuid(announcement_id) else None
    if not announcement:
        return jsonify(error={"code": "NOT_FOUND", "message": "Announcement not found"}), 404
    _, business, error = get_authorized_business(announcement.business_id)
    if error:
        return error
    existing = db.session.query(BOSAnnouncementRead).filter_by(announcement_id=announcement.id, user_id=current.user_id).first()
    if not existing:
        db.session.add(BOSAnnouncementRead(announcement_id=announcement.id, user_id=current.user_id))
        log_bos_event(business.id, current.user_id, "announcement_read", "announcement", announcement.id)
        db.session.commit()
    return jsonify(status="ok")


@bos_blueprint.route("/business-os/ai/action-proposals", methods=["GET"])
def ai_action_proposals():
    business_id = request.args.get("business_id")
    current, business, error = get_authorized_business(business_id)
    if error:
        return error
    rows = db.session.query(BOSAIActionProposal).filter_by(business_id=business.id).order_by(BOSAIActionProposal.created_at.desc()).all()
    return jsonify(proposals=[{"id": str(row.id), "action_type": row.action_type, "payload": row.payload,
                               "rationale": row.rationale, "status": row.status,
                               "created_at": row.created_at.isoformat()} for row in rows])


@bos_blueprint.post("/business-os/ai/action-proposals/<proposal_id>/<decision>")
def decide_ai_action_proposal(proposal_id, decision):
    proposal = db.session.get(BOSAIActionProposal, valid_uuid(proposal_id)) if valid_uuid(proposal_id) else None
    if not proposal:
        return jsonify(error={"code": "NOT_FOUND", "message": "Action proposal not found"}), 404
    current, business, error = get_authorized_business(proposal.business_id, edit=True)
    if error:
        return error
    if decision not in {"approve", "reject"}:
        return jsonify(error={"code": "NOT_FOUND", "message": "Proposal action not found"}), 404
    if proposal.status != "pending":
        return jsonify(error={"code": "CONFLICT", "message": "Proposal has already been decided"}), 409
    if proposal.requested_by_user_id == current.user_id:
        return jsonify(error={"code": "FORBIDDEN", "message": "Self-approval is not allowed for consequential AI proposals"}), 403
    proposal.status = "approved" if decision == "approve" else "rejected"
    proposal.reviewed_by_user_id = current.user_id
    proposal.decided_at = datetime.now(timezone.utc)
    log_bos_event(business.id, current.user_id, "ai_action_proposal_decided", "ai_action_proposal", proposal.id,
                  new={"status": proposal.status, "action_type": proposal.action_type})
    db.session.commit()
    return jsonify(proposal={"id": str(proposal.id), "status": proposal.status, "action_type": proposal.action_type})