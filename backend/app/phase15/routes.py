"""Phase 15 boardroom and governed autopilot REST APIs."""

import uuid
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from ..bos.models import BOSApproval, BOSTask
from ..bos.policies import get_authorized_business, log_bos_event
from ..extensions import db
from ..finance.models import FinanceTransaction
from ..notifications.models import Notification
from ..phase12.models import COMMeeting, PMMilestone
from ..phase14.models import AIExecutive
from .models import (
    Boardroom, BoardMember, BoardCommittee, BoardGovernanceRule, BoardMeeting,
    BoardMeetingParticipant, BoardDecision, BoardResolution, BoardAction,
    BoardDocument, AutopilotConfig, AutomationRule, AutomationExecution, AutopilotAlert,
)

phase15_blueprint = Blueprint("phase15", __name__)

BOARD_STATUSES = {"draft", "proposed", "awaiting_approval", "scheduled", "confirmed", "in_progress", "completed", "postponed", "cancelled", "archived"}
DECISION_STATUSES = {"proposed", "evidence_collected", "under_review", "submitted", "approved", "rejected", "deferred", "withdrawn", "archived"}
AUTOMATION_STATUSES = {"draft", "testing", "awaiting_approval", "approved", "active", "paused", "failed", "disabled", "archived"}
LOW_RISK_ACTIONS = {"create_task", "create_internal_report", "create_notification", "send_internal_notification", "prepare_document_draft", "escalate_issue"}
PROHIBITED_ACTIONS = {
    "transfer_money", "withdraw_funds", "access_bank_credentials", "sign_contract",
    "statutory_filing", "appoint_director", "remove_director", "issue_shares",
    "change_ownership", "change_voting_rights", "hire_employee", "terminate_employee",
    "legal_determination", "delete_audit_evidence", "bypass_approval",
    "grant_permissions", "access_other_organization",
}


def _uuid(value):
    try:
        return uuid.UUID(str(value))
    except (TypeError, ValueError):
        return None


def _body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, (jsonify(error={"code": "VALIDATION_ERROR", "message": "A JSON object is required"}), 400)
    if len(request.get_data(cache=True)) > 65536:
        return None, (jsonify(error={"code": "PAYLOAD_TOO_LARGE", "message": "Request body is too large"}), 413)
    return data, None


def _text(value, field, limit=180, required=True):
    if not isinstance(value, str):
        return None, f"{field} must be text"
    value = value.strip()
    if required and not value:
        return None, f"{field} is required"
    if len(value) > limit:
        return None, f"{field} must be at most {limit} characters"
    return value, None


def _datetime(value, field):
    if not isinstance(value, str):
        return None, f"{field} must be ISO-8601"
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed, None
    except ValueError:
        return None, f"{field} must be ISO-8601"


def _error(code, message, status):
    return jsonify(error={"code": code, "message": message}), status


def _boardroom(business_id):
    return db.session.query(Boardroom).filter_by(business_id=business_id, status="active").first()


@phase15_blueprint.get("/phase15/dashboard")
def dashboard():
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    boardroom = _boardroom(business.id)
    base = {"boardroom": None}
    if boardroom:
        members = db.session.query(BoardMember).filter_by(boardroom_id=boardroom.id).all()
        meetings = db.session.query(BoardMeeting).filter_by(boardroom_id=boardroom.id).all()
        decisions = db.session.query(BoardDecision).filter_by(boardroom_id=boardroom.id).all()
        actions = db.session.query(BoardAction).filter_by(boardroom_id=boardroom.id).all()
        base = {
            "boardroom": {"id": str(boardroom.id), "name": boardroom.name, "status": boardroom.status},
            "total_members": len(members),
            "human_members": sum(row.participant_type == "human" and row.status == "active" for row in members),
            "ai_participants": sum(row.participant_type == "ai" and row.status == "active" for row in members),
            "upcoming_meetings": sum(row.status in {"scheduled", "confirmed"} for row in meetings),
            "open_decisions": sum(row.status not in {"approved", "rejected", "withdrawn", "archived"} for row in decisions),
            "pending_actions": sum(row.status not in {"completed", "verified", "cancelled"} for row in actions),
            "overdue_actions": sum(
                row.status not in {"completed", "verified", "cancelled"}
                and row.due_at is not None
                and row.due_at.replace(tzinfo=timezone.utc if row.due_at.tzinfo is None else row.due_at.tzinfo) < datetime.now(timezone.utc)
                for row in actions
            ),
            "completed_actions": sum(row.status in {"completed", "verified"} for row in actions),
            "active_governance_rules": db.session.query(BoardGovernanceRule).filter_by(boardroom_id=boardroom.id, status="active").count(),
        }
    config = db.session.query(AutopilotConfig).filter_by(business_id=business.id).first()
    rules = db.session.query(AutomationRule).filter_by(business_id=business.id).all()
    executions = db.session.query(AutomationExecution).filter_by(business_id=business.id).all()
    base["autopilot"] = {
        "mode": config.mode if config else "off",
        "authority_level": config.authority_level if config else 0,
        "emergency_suspended": config.emergency_suspended if config else False,
        "active_automations": sum(row.status == "active" for row in rules),
        "paused_automations": sum(row.status == "paused" for row in rules),
        "failed_executions": sum(row.status == "failed" for row in executions),
        "pending_approvals": sum(row.status == "awaiting_approval" for row in executions),
        "recent_executions": sum(row.status in {"completed", "failed", "cancelled"} for row in executions),
        "open_alerts": db.session.query(AutopilotAlert).filter_by(business_id=business.id, status="open").count(),
    }
    base["disclaimer"] = "AI participants and recommendations are advisory. Human governance and legal authority remain required."
    return jsonify(dashboard=base)


@phase15_blueprint.route("/phase15/boardrooms", methods=["GET", "POST"])
def boardrooms():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        row = _boardroom(business.id)
        return jsonify(boardroom=None if not row else {
            "id": str(row.id), "name": row.name, "status": row.status,
            "constitution_summary": row.constitution_summary,
            "voting_rules": row.voting_rules, "quorum_rules": row.quorum_rules,
        })
    if not isinstance(data, dict):
        return _error("VALIDATION_ERROR", "A JSON object is required", 400)
    name, issue = _text(data.get("name"), "name")
    if issue:
        return _error("VALIDATION_ERROR", issue, 400)
    if _boardroom(business.id):
        return _error("CONFLICT", "The business already has an active boardroom", 409)
    row = Boardroom(
        business_id=business.id, name=name,
        constitution_summary=str(data.get("constitution_summary") or "")[:8000] or None,
        voting_rules=data.get("voting_rules", {}) if isinstance(data.get("voting_rules", {}), dict) else {},
        quorum_rules=data.get("quorum_rules", {}) if isinstance(data.get("quorum_rules", {}), dict) else {},
        created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "boardroom_created", "boardroom", row.id)
    db.session.commit()
    return jsonify(boardroom={"id": str(row.id), "name": row.name, "status": row.status}), 201


@phase15_blueprint.route("/phase15/members", methods=["GET", "POST"])
def members():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    boardroom = _boardroom(business.id)
    if not boardroom:
        return _error("NOT_FOUND", "Active boardroom not found", 404)
    if request.method == "GET":
        rows = db.session.query(BoardMember).filter_by(boardroom_id=boardroom.id).order_by(BoardMember.created_at.desc()).all()
        return jsonify(members=[{
            "id": str(row.id), "participant_type": row.participant_type,
            "name": row.name, "role": row.role, "status": row.status,
            "voting_eligible": row.voting_eligible,
            "ai_executive_id": str(row.ai_executive_id) if row.ai_executive_id else None,
        } for row in rows])
    if not isinstance(data, dict):
        return _error("VALIDATION_ERROR", "A JSON object is required", 400)
    name, issue = _text(data.get("name"), "name")
    role, issue2 = _text(data.get("role"), "role")
    if issue or issue2:
        return _error("VALIDATION_ERROR", issue or issue2, 400)
    participant_type = data.get("participant_type", "human")
    if participant_type not in {"human", "ai"}:
        return _error("VALIDATION_ERROR", "participant_type must be human or ai", 400)
    ai_id = _uuid(data.get("ai_executive_id")) if participant_type == "ai" else None
    if participant_type == "ai":
        executive = db.session.query(AIExecutive).filter_by(id=ai_id, business_id=business.id, status="active").first() if ai_id else None
        if not executive:
            return _error("VALIDATION_ERROR", "ai_executive_id must identify an active executive in this business", 400)
    user_id = _uuid(data.get("user_id")) if participant_type == "human" else None
    profile = data.get("profile", {})
    if not isinstance(profile, dict):
        return _error("VALIDATION_ERROR", "profile must be a JSON object", 400)
    row = BoardMember(
        boardroom_id=boardroom.id, business_id=business.id,
        user_id=user_id, ai_executive_id=ai_id,
        participant_type=participant_type, name=name, role=role,
        voting_eligible=participant_type == "human" and bool(data.get("voting_eligible", True)),
        profile=profile, created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "board_member_added", "board_member", row.id)
    db.session.commit()
    return jsonify(member={"id": str(row.id), "participant_type": row.participant_type, "name": row.name, "role": row.role}), 201


@phase15_blueprint.route("/phase15/committees", methods=["GET", "POST"])
def committees():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    boardroom = _boardroom(business.id)
    if not boardroom:
        return _error("NOT_FOUND", "Active boardroom not found", 404)
    if request.method == "GET":
        rows = db.session.query(BoardCommittee).filter_by(boardroom_id=boardroom.id).all()
        return jsonify(committees=[{"id": str(r.id), "name": r.name, "purpose": r.purpose, "status": r.status} for r in rows])
    name, issue = _text(data.get("name"), "name")
    if issue:
        return _error("VALIDATION_ERROR", issue, 400)
    charter = data.get("charter", {})
    if not isinstance(charter, dict):
        return _error("VALIDATION_ERROR", "charter must be a JSON object", 400)
    row = BoardCommittee(boardroom_id=boardroom.id, business_id=business.id, name=name,
                         purpose=str(data.get("purpose") or "")[:8000] or None,
                         charter=charter, created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "board_committee_created", "board_committee", row.id)
    db.session.commit()
    return jsonify(committee={"id": str(row.id), "name": row.name, "status": row.status}), 201


@phase15_blueprint.route("/phase15/governance-rules", methods=["GET", "POST"])
def governance_rules():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    boardroom = _boardroom(business.id)
    if not boardroom:
        return _error("NOT_FOUND", "Active boardroom not found", 404)
    if request.method == "GET":
        rows = db.session.query(BoardGovernanceRule).filter_by(boardroom_id=boardroom.id).all()
        return jsonify(rules=[{
            "id": str(r.id), "rule_type": r.rule_type, "name": r.name,
            "configuration": r.configuration, "source_reference": r.source_reference, "status": r.status,
        } for r in rows])
    name, issue = _text(data.get("name"), "name")
    rule_type, issue2 = _text(data.get("rule_type"), "rule_type", 48)
    if issue or issue2:
        return _error("VALIDATION_ERROR", issue or issue2, 400)
    configuration = data.get("configuration", {})
    if not isinstance(configuration, dict):
        return _error("VALIDATION_ERROR", "configuration must be a JSON object", 400)
    row = BoardGovernanceRule(boardroom_id=boardroom.id, business_id=business.id,
                              rule_type=rule_type, name=name, configuration=configuration,
                              source_reference=str(data.get("source_reference") or "")[:255] or None,
                              created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "board_governance_rule_created", "board_governance_rule", row.id)
    db.session.commit()
    return jsonify(rule={"id": str(row.id), "name": row.name, "status": row.status}), 201


@phase15_blueprint.route("/phase15/meetings", methods=["GET", "POST"])
def meetings():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    boardroom = _boardroom(business.id)
    if not boardroom:
        return _error("NOT_FOUND", "Active boardroom not found", 404)
    if request.method == "GET":
        rows = db.session.query(BoardMeeting).filter_by(boardroom_id=boardroom.id).order_by(BoardMeeting.scheduled_at.desc()).all()
        return jsonify(meetings=[{
            "id": str(r.id), "reference": r.reference, "title": r.title,
            "meeting_type": r.meeting_type, "scheduled_at": r.scheduled_at.isoformat(),
            "status": r.status,
        } for r in rows])
    title, issue = _text(data.get("title"), "title")
    reference, issue2 = _text(data.get("reference"), "reference", 64)
    scheduled, issue3 = _datetime(data.get("scheduled_at"), "scheduled_at")
    if issue or issue2 or issue3:
        return _error("VALIDATION_ERROR", issue or issue2 or issue3, 400)
    end = None
    if data.get("end_at"):
        end, issue4 = _datetime(data["end_at"], "end_at")
        if issue4:
            return _error("VALIDATION_ERROR", issue4, 400)
    agenda = data.get("agenda", [])
    if not isinstance(agenda, list):
        return _error("VALIDATION_ERROR", "agenda must be a list", 400)
    meeting_type = str(data.get("meeting_type") or "ordinary")[:48]
    communication = COMMeeting(
        business_id=business.id, title=title, start_at=scheduled,
        end_at=end or scheduled, created_by_user_id=current.user_id,
    )
    db.session.add(communication)
    db.session.flush()
    row = BoardMeeting(
        boardroom_id=boardroom.id, business_id=business.id,
        communication_meeting_id=communication.id, reference=reference,
        title=title, meeting_type=meeting_type, scheduled_at=scheduled, end_at=end,
        timezone_name=str(data.get("timezone_name") or "Africa/Nairobi")[:64],
        venue=str(data.get("venue") or "")[:255] or None,
        online_link=str(data.get("online_link") or "")[:255] or None,
        agenda=agenda, objectives=str(data.get("objectives") or "")[:8000] or None,
        status="scheduled", created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "board_meeting_created", "board_meeting", row.id)
    db.session.commit()
    return jsonify(meeting={"id": str(row.id), "reference": row.reference, "status": row.status}), 201


@phase15_blueprint.get("/phase15/meetings/<meeting_id>/pack")
def meeting_pack(meeting_id):
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    mid = _uuid(meeting_id)
    meeting = db.session.query(BoardMeeting).filter_by(id=mid, business_id=business.id).first() if mid else None
    if not meeting:
        return _error("NOT_FOUND", "Meeting not found", 404)
    resolution_status = db.session.query(BoardResolution).filter_by(boardroom_id=meeting.boardroom_id).count()
    overdue_actions = db.session.query(BoardAction).filter(
        BoardAction.boardroom_id == meeting.boardroom_id,
        BoardAction.status.notin_(["completed", "verified", "cancelled"]),
        BoardAction.due_at.is_not(None),
        BoardAction.due_at < datetime.now(timezone.utc),
    ).count()
    posted_finance = db.session.query(FinanceTransaction).filter_by(business_id=business.id, status="posted").count()
    overdue_milestones = db.session.query(PMMilestone).filter(
        PMMilestone.status.notin_(["completed", "cancelled"]),
        PMMilestone.due_date.is_not(None),
        PMMilestone.due_date < datetime.now(timezone.utc),
    ).count()
    return jsonify(board_pack={
        "meeting": {"reference": meeting.reference, "title": meeting.title,
                    "meeting_type": meeting.meeting_type,
                    "scheduled_at": meeting.scheduled_at.isoformat(),
                    "agenda": meeting.agenda},
        "sections": {
            "executive_summary": "Source-record summary prepared for human review.",
            "financial_summary": {"source": "FinanceTransaction", "posted_transaction_count": posted_finance},
            "project_summary": {"overdue_milestone_count": overdue_milestones},
            "resolution_summary": {"resolution_record_count": resolution_status},
            "action_summary": {"overdue_action_count": overdue_actions},
        },
        "traceability": {
            "verified_records": ["FinanceTransaction", "PMMilestone", "BoardResolution", "BoardAction"],
            "missing_information": "Detailed management reports and supporting documents must be attached before approval.",
            "assumptions": [],
            "ai_status": "No financial or attendance figures are fabricated.",
        },
        "disclaimer": "Prepared information requires human approval. AI-generated content is not a legal minute or resolution.",
    })


@phase15_blueprint.route("/phase15/decisions", methods=["GET", "POST"])
def decisions():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    boardroom = _boardroom(business.id)
    if not boardroom:
        return _error("NOT_FOUND", "Active boardroom not found", 404)
    if request.method == "GET":
        rows = db.session.query(BoardDecision).filter_by(boardroom_id=boardroom.id).order_by(BoardDecision.created_at.desc()).all()
        return jsonify(decisions=[{
            "id": str(r.id), "reference": r.reference, "title": r.title,
            "category": r.category, "status": r.status,
        } for r in rows])
    title, issue = _text(data.get("title"), "title")
    reference, issue2 = _text(data.get("reference"), "reference", 64)
    description, issue3 = _text(data.get("description"), "description", 8000)
    if issue or issue2 or issue3:
        return _error("VALIDATION_ERROR", issue or issue2 or issue3, 400)
    evidence = data.get("evidence", {})
    alternatives = data.get("alternatives", [])
    ai_analysis = data.get("ai_analysis", {})
    if not isinstance(evidence, dict) or not isinstance(alternatives, list) or not isinstance(ai_analysis, dict):
        return _error("VALIDATION_ERROR", "evidence and ai_analysis must be objects; alternatives must be a list", 400)
    row = BoardDecision(
        boardroom_id=boardroom.id, business_id=business.id,
        reference=reference, title=title, description=description,
        category=str(data.get("category") or "other")[:48],
        evidence=evidence, alternatives=alternatives, ai_analysis=ai_analysis,
        created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "board_decision_proposed", "board_decision", row.id)
    db.session.commit()
    return jsonify(decision={"id": str(row.id), "reference": row.reference, "status": row.status}), 201


@phase15_blueprint.post("/phase15/decisions/<decision_id>/<decision>")
def decide_decision(decision_id, decision):
    rid = _uuid(decision_id)
    row = db.session.query(BoardDecision).filter_by(id=rid).first() if rid else None
    if not row:
        return _error("NOT_FOUND", "Decision not found", 404)
    current, business, error = get_authorized_business(row.business_id, edit=True)
    if error:
        return error
    if decision not in {"approve", "reject", "defer", "withdraw"}:
        return _error("NOT_FOUND", "Decision action not found", 404)
    if row.status not in {"proposed", "evidence_collected", "under_review", "submitted"}:
        return _error("CONFLICT", "Decision has already reached a final or withdrawn state", 409)
    if row.created_by_user_id == current.user_id:
        return _error("FORBIDDEN", "Segregation of duties prevents self-approval", 403)
    data, error = _body()
    if error:
        return error
    row.status = {"approve": "approved", "reject": "rejected", "defer": "deferred", "withdraw": "withdrawn"}[decision]
    row.human_decision = str(data.get("comments") or "")[:8000] or None
    row.decided_by_user_id = current.user_id
    row.decided_at = datetime.now(timezone.utc)
    log_bos_event(business.id, current.user_id, "board_decision_decided", "board_decision", row.id,
                   new={"status": row.status, "human_decision": row.human_decision})
    db.session.commit()
    return jsonify(decision={"id": str(row.id), "status": row.status})


@phase15_blueprint.route("/phase15/resolutions", methods=["GET", "POST"])
def resolutions():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    boardroom = _boardroom(business.id)
    if not boardroom:
        return _error("NOT_FOUND", "Active boardroom not found", 404)
    if request.method == "GET":
        rows = db.session.query(BoardResolution).filter_by(boardroom_id=boardroom.id).order_by(BoardResolution.created_at.desc()).all()
        return jsonify(resolutions=[{"id": str(r.id), "reference": r.reference, "title": r.title, "status": r.status} for r in rows])
    reference, issue = _text(data.get("reference"), "reference", 64)
    title, issue2 = _text(data.get("title"), "title")
    text, issue3 = _text(data.get("text"), "text", 8000)
    if issue or issue2 or issue3:
        return _error("VALIDATION_ERROR", issue or issue2 or issue3, 400)
    row = BoardResolution(boardroom_id=boardroom.id, business_id=business.id,
                          reference=reference, title=title, text=text,
                          created_by_user_id=current.user_id)
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "board_resolution_draft_created", "board_resolution", row.id)
    db.session.commit()
    return jsonify(resolution={"id": str(row.id), "reference": row.reference, "status": row.status}), 201


@phase15_blueprint.post("/phase15/resolutions/<resolution_id>/<decision>")
def decide_resolution(resolution_id, decision):
    rid = _uuid(resolution_id)
    row = db.session.query(BoardResolution).filter_by(id=rid).first() if rid else None
    if not row:
        return _error("NOT_FOUND", "Resolution not found", 404)
    current, business, error = get_authorized_business(row.business_id, edit=True)
    if error:
        return error
    if decision not in {"approve", "reject", "withdraw"}:
        return _error("NOT_FOUND", "Resolution action not found", 404)
    if row.status not in {"draft", "proposed", "review"}:
        return _error("CONFLICT", "Resolution has already been decided", 409)
    if row.created_by_user_id == current.user_id:
        return _error("FORBIDDEN", "Segregation of duties prevents self-approval", 403)
    row.status = {"approve": "approved", "reject": "rejected", "withdraw": "withdrawn"}[decision]
    if decision == "approve":
        row.approved_at = datetime.now(timezone.utc)
    log_bos_event(business.id, current.user_id, "board_resolution_decided", "board_resolution", row.id,
                   new={"status": row.status})
    db.session.commit()
    return jsonify(resolution={"id": str(row.id), "status": row.status})


@phase15_blueprint.route("/phase15/actions", methods=["GET", "POST"])
def actions():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    boardroom = _boardroom(business.id)
    if not boardroom:
        return _error("NOT_FOUND", "Active boardroom not found", 404)
    if request.method == "GET":
        rows = db.session.query(BoardAction).filter_by(boardroom_id=boardroom.id).order_by(BoardAction.created_at.desc()).all()
        now = datetime.now(timezone.utc)
        return jsonify(actions=[{
            "id": str(r.id), "reference": r.reference, "title": r.title,
            "status": r.status, "due_at": r.due_at.isoformat() if r.due_at else None,
            "overdue": r.status not in {"completed", "verified", "cancelled"}
                       and r.due_at is not None
                       and r.due_at.replace(tzinfo=timezone.utc if r.due_at.tzinfo is None else r.due_at.tzinfo) < now,
        } for r in rows])
    reference, issue = _text(data.get("reference"), "reference", 64)
    title, issue2 = _text(data.get("title"), "title")
    if issue or issue2:
        return _error("VALIDATION_ERROR", issue or issue2, 400)
    due_at = None
    if data.get("due_at"):
        due_at, issue3 = _datetime(data["due_at"], "due_at")
        if issue3:
            return _error("VALIDATION_ERROR", issue3, 400)
    responsible_id = _uuid(data.get("responsible_user_id")) if data.get("responsible_user_id") else None
    department_id = _uuid(data.get("department_id")) if data.get("department_id") else None
    row = BoardAction(
        boardroom_id=boardroom.id, business_id=business.id,
        reference=reference, title=title,
        description=str(data.get("description") or "")[:8000] or None,
        responsible_user_id=responsible_id, department_id=department_id,
        priority=str(data.get("priority") or "normal")[:16], due_at=due_at,
        created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "board_action_created", "board_action", row.id)
    db.session.commit()
    return jsonify(action={"id": str(row.id), "reference": row.reference, "status": row.status}), 201


@phase15_blueprint.post("/phase15/actions/<action_id>/status")
def action_status(action_id):
    data, error = _body()
    if error:
        return error
    aid = _uuid(action_id)
    row = db.session.query(BoardAction).filter_by(id=aid).first() if aid else None
    if not row:
        return _error("NOT_FOUND", "Board action not found", 404)
    current, business, error = get_authorized_business(row.business_id, edit=True)
    if error:
        return error
    status = data.get("status")
    allowed = {"not_started", "assigned", "in_progress", "awaiting_approval", "blocked", "overdue", "completed", "verified", "cancelled"}
    if status not in allowed:
        return _error("VALIDATION_ERROR", "Invalid board action status", 400)
    evidence = data.get("completion_evidence", {})
    if not isinstance(evidence, dict):
        return _error("VALIDATION_ERROR", "completion_evidence must be a JSON object", 400)
    row.status = status
    if evidence:
        row.completion_evidence = evidence
    log_bos_event(business.id, current.user_id, "board_action_status_updated", "board_action", row.id,
                   new={"status": status, "completion_evidence": evidence})
    db.session.commit()
    return jsonify(action={"id": str(row.id), "status": row.status})


@phase15_blueprint.route("/phase15/documents", methods=["GET", "POST"])
def documents():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    boardroom = _boardroom(business.id)
    if not boardroom:
        return _error("NOT_FOUND", "Active boardroom not found", 404)
    if request.method == "GET":
        rows = db.session.query(BoardDocument).filter_by(boardroom_id=boardroom.id).order_by(BoardDocument.created_at.desc()).all()
        return jsonify(documents=[{
            "id": str(r.id), "title": r.title, "document_type": r.document_type,
            "classification": r.classification, "status": r.status,
        } for r in rows])
    title, issue = _text(data.get("title"), "title")
    document_type, issue2 = _text(data.get("document_type"), "document_type", 48)
    if issue or issue2:
        return _error("VALIDATION_ERROR", issue or issue2, 400)
    row = BoardDocument(
        boardroom_id=boardroom.id, business_id=business.id,
        title=title, document_type=document_type,
        classification=str(data.get("classification") or "confidential")[:24],
        content_reference=str(data.get("content_reference") or "")[:255] or None,
        source_reference=str(data.get("source_reference") or "")[:255] or None,
        created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "board_document_recorded", "board_document", row.id)
    db.session.commit()
    return jsonify(document={"id": str(row.id), "title": row.title, "status": row.status}), 201


@phase15_blueprint.route("/phase15/autopilot/config", methods=["GET", "PUT"])
def autopilot_config():
    data = request.get_json(silent=True) if request.method == "PUT" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "PUT")
    if error:
        return error
    row = db.session.query(AutopilotConfig).filter_by(business_id=business.id).first()
    if request.method == "GET":
        if not row:
            return jsonify(config={"mode": "off", "authority_level": 0, "emergency_suspended": False,
                                   "allowed_actions": [], "execution_limits": {}, "approval_rules": {}})
        return jsonify(config={
            "mode": row.mode, "authority_level": row.authority_level,
            "enabled_departments": row.enabled_departments,
            "enabled_executives": row.enabled_executives,
            "allowed_actions": row.allowed_actions,
            "approval_rules": row.approval_rules,
            "spending_limits": row.spending_limits,
            "execution_limits": row.execution_limits,
            "emergency_suspended": row.emergency_suspended,
        })
    if not isinstance(data, dict):
        return _error("VALIDATION_ERROR", "A JSON object is required", 400)
    mode = data.get("mode", "off")
    if mode not in {"off", "monitor", "recommend", "assisted", "controlled"}:
        return _error("VALIDATION_ERROR", "Invalid autopilot mode", 400)
    authority = data.get("authority_level", 0)
    if not isinstance(authority, int) or authority not in range(0, 5):
        return _error("VALIDATION_ERROR", "authority_level must be an integer from 0 to 4", 400)
    for field in ("enabled_departments", "enabled_executives", "allowed_actions"):
        if field in data and not isinstance(data[field], list):
            return _error("VALIDATION_ERROR", f"{field} must be a list", 400)
    for field in ("approval_rules", "spending_limits", "execution_limits"):
        if field in data and not isinstance(data[field], dict):
            return _error("VALIDATION_ERROR", f"{field} must be a JSON object", 400)
    if not row:
        row = AutopilotConfig(business_id=business.id, updated_by_user_id=current.user_id)
        db.session.add(row)
        db.session.flush()
    row.mode = mode
    row.authority_level = authority
    for field in ("enabled_departments", "enabled_executives", "allowed_actions"):
        if field in data:
            setattr(row, field, data[field])
    for field in ("approval_rules", "spending_limits", "execution_limits"):
        if field in data:
            setattr(row, field, data[field])
    row.updated_by_user_id = current.user_id
    log_bos_event(business.id, current.user_id, "autopilot_config_updated", "autopilot_config", row.id,
                   new={"mode": mode, "authority_level": authority})
    db.session.commit()
    return jsonify(config={"mode": row.mode, "authority_level": row.authority_level,
                           "emergency_suspended": row.emergency_suspended})


@phase15_blueprint.post("/phase15/autopilot/emergency-suspension")
def emergency_suspension():
    data, error = _body()
    if error:
        return error
    current, business, error = get_authorized_business(data.get("business_id"), edit=True)
    if error:
        return error
    row = db.session.query(AutopilotConfig).filter_by(business_id=business.id).first()
    if not row:
        row = AutopilotConfig(business_id=business.id, updated_by_user_id=current.user_id)
        db.session.add(row)
    if data.get("activate") is True:
        reason = str(data.get("reason") or "")[:2000].strip()
        if not reason:
            return _error("VALIDATION_ERROR", "reason is required to activate the emergency suspension", 400)
        row.emergency_suspended = True
        row.suspension_reason = reason
        row.suspended_by_user_id = current.user_id
        row.suspended_at = datetime.now(timezone.utc)
        event = "autopilot_emergency_suspended"
    elif data.get("activate") is False:
        if not row.emergency_suspended:
            return _error("CONFLICT", "Emergency suspension is already inactive", 409)
        row.emergency_suspended = False
        row.suspension_reason = None
        row.suspended_by_user_id = None
        row.suspended_at = None
        event = "autopilot_emergency_resumed"
    else:
        return _error("VALIDATION_ERROR", "activate must be true or false", 400)
    log_bos_event(business.id, current.user_id, event, "autopilot_config", row.id)
    db.session.commit()
    return jsonify(config={"emergency_suspended": row.emergency_suspended})


@phase15_blueprint.route("/phase15/automation-rules", methods=["GET", "POST"])
def automation_rules():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(AutomationRule).filter_by(business_id=business.id).order_by(AutomationRule.created_at.desc()).all()
        return jsonify(rules=[{
            "id": str(r.id), "name": r.name, "trigger": r.trigger,
            "conditions": r.conditions, "action": r.action,
            "risk_classification": r.risk_classification,
            "authority_level": r.authority_level, "approval_required": r.approval_required,
            "status": r.status, "test_mode": r.test_mode,
        } for r in rows])
    name, issue = _text(data.get("name"), "name")
    if issue:
        return _error("VALIDATION_ERROR", issue, 400)
    trigger = data.get("trigger", {})
    conditions = data.get("conditions", {})
    action = data.get("action", {})
    schedule = data.get("schedule", {})
    if not all(isinstance(value, dict) for value in (trigger, conditions, action, schedule)):
        return _error("VALIDATION_ERROR", "trigger, conditions, action and schedule must be JSON objects", 400)
    action_name = action.get("type")
    if action_name in PROHIBITED_ACTIONS:
        return _error("VALIDATION_ERROR", "This prohibited action cannot be configured", 400)
    risk = data.get("risk_classification", "low")
    if risk not in {"low", "medium", "high", "critical"}:
        return _error("VALIDATION_ERROR", "Invalid risk classification", 400)
    authority = data.get("authority_level", 2)
    if not isinstance(authority, int) or authority not in range(0, 5):
        return _error("VALIDATION_ERROR", "authority_level must be an integer from 0 to 4", 400)
    row = AutomationRule(
        business_id=business.id, name=name,
        description=str(data.get("description") or "")[:8000] or None,
        trigger=trigger, conditions=conditions, action=action, schedule=schedule,
        risk_classification=risk, authority_level=authority,
        approval_required=bool(data.get("approval_required", True)),
        execution_limits=data.get("execution_limits", {}) if isinstance(data.get("execution_limits", {}), dict) else {},
        test_mode=bool(data.get("test_mode", True)),
        created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "automation_rule_created", "automation_rule", row.id)
    db.session.commit()
    return jsonify(rule={"id": str(row.id), "name": row.name, "status": row.status}), 201


@phase15_blueprint.post("/phase15/automation-rules/<rule_id>/approve")
def approve_rule(rule_id):
    data, error = _body()
    if error:
        return error
    rid = _uuid(rule_id)
    row = db.session.query(AutomationRule).filter_by(id=rid).first() if rid else None
    if not row:
        return _error("NOT_FOUND", "Automation rule not found", 404)
    current, business, error = get_authorized_business(row.business_id, edit=True)
    if error:
        return error
    if row.status not in {"draft", "testing", "awaiting_approval"}:
        return _error("CONFLICT", "Automation rule cannot be approved in this status", 409)
    if row.created_by_user_id == current.user_id:
        return _error("FORBIDDEN", "Segregation of duties prevents self-approval", 403)
    row.status = "active"
    row.test_mode = bool(data.get("test_mode", False))
    row.approved_by_user_id = current.user_id
    row.approved_at = datetime.now(timezone.utc)
    log_bos_event(business.id, current.user_id, "automation_rule_approved", "automation_rule", row.id)
    db.session.commit()
    return jsonify(rule={"id": str(row.id), "status": row.status, "test_mode": row.test_mode})


@phase15_blueprint.post("/phase15/automation-rules/<rule_id>/execute")
def execute_rule(rule_id):
    data, error = _body()
    if error:
        return error
    rid = _uuid(rule_id)
    rule = db.session.query(AutomationRule).filter_by(id=rid).first() if rid else None
    if not rule:
        return _error("NOT_FOUND", "Automation rule not found", 404)
    current, business, error = get_authorized_business(rule.business_id)
    if error:
        return error
    idempotency_key = str(data.get("idempotency_key") or "")[:128].strip()
    if not idempotency_key:
        return _error("VALIDATION_ERROR", "idempotency_key is required", 400)
    existing = db.session.query(AutomationExecution).filter_by(
        business_id=business.id, idempotency_key=idempotency_key
    ).first()
    if existing:
        return jsonify(execution={
            "id": str(existing.id), "status": existing.status,
            "duplicate": True, "result": existing.result,
        })
    config = db.session.query(AutopilotConfig).filter_by(business_id=business.id).first()
    mode = config.mode if config else "off"
    authority = config.authority_level if config else 0
    allowed_actions = set(config.allowed_actions if config else [])
    checks = {
        "authenticated": True,
        "business_member": True,
        "rule_active": rule.status == "active",
        "mode": mode,
        "emergency_suspended": bool(config and config.emergency_suspended),
        "authority_level": authority,
        "rule_authority_level": rule.authority_level,
        "action_type": rule.action.get("type"),
    }
    testable_status = rule.status in {"draft", "testing"} and rule.test_mode
    if rule.status != "active" and not testable_status:
        status = "rejected"
        result = {"reason": "Automation rule is not active"}
    elif not config or mode in {"off", "monitor", "recommend"}:
        status = "rejected"
        result = {"reason": f"Mode '{mode}' does not permit autonomous execution"}
    elif config.emergency_suspended:
        status = "suspended"
        result = {"reason": "Business emergency suspension is active"}
    elif rule.action.get("type") in PROHIBITED_ACTIONS:
        status = "rejected"
        result = {"reason": "Prohibited action blocked"}
    elif rule.test_mode:
        status = "completed"
        result = {"test_passed": True, "executed": False, "reason": "Test mode never changes business records"}
    elif rule.approval_required or rule.risk_classification in {"high", "critical"} or rule.action.get("type") not in LOW_RISK_ACTIONS:
        status = "awaiting_approval"
        result = {"reason": "A human approval is required"}
    elif mode not in {"assisted", "controlled"} or authority < rule.authority_level:
        status = "rejected"
        result = {"reason": "Configured authority or mode is insufficient"}
    elif rule.action.get("type") not in allowed_actions and rule.action.get("type") not in LOW_RISK_ACTIONS:
        status = "rejected"
        result = {"reason": "Action is not explicitly allowed"}
    else:
        status = "completed"
        result = {"executed": False, "reason": "Execution plan validated"}
        action_type = rule.action.get("type")
        if action_type == "create_task":
            title = str(rule.action.get("title") or rule.name)[:180]
            task = BOSTask(
                business_id=business.id, title=title,
                description=str(rule.action.get("description") or "")[:8000] or None,
                priority=str(rule.action.get("priority") or "normal")[:16],
                status="not_started", source="autopilot",
                created_by_user_id=current.user_id,
            )
            db.session.add(task)
            db.session.flush()
            result = {"executed": True, "resource": "bos_task", "resource_id": str(task.id)}
        elif action_type in {"create_notification", "send_internal_notification"}:
            db.session.add(Notification(
                business_id=business.id, user_id=current.user_id,
                category="autopilot", title=rule.name,
                message=str(rule.action.get("message") or "Autopilot generated an internal notification.")[:8000],
                link="/phase15-autopilot.html",
            ))
            result = {"executed": True, "resource": "internal_notification"}
    execution = AutomationExecution(
        business_id=business.id, rule_id=rule.id,
        idempotency_key=idempotency_key,
        trigger_snapshot=data.get("trigger", {}),
        requested_action=rule.action,
        permission_checks=checks,
        status=status, result=result,
        actor_user_id=current.user_id,
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc) if status in {"completed", "rejected", "suspended"} else None,
    )
    if status == "awaiting_approval":
        db.session.add(execution)
        db.session.flush()
        approval = BOSApproval(
            business_id=business.id, requester_user_id=current.user_id,
            approval_type="autopilot_action", resource_type="automation_execution",
            resource_id=execution.id,
        )
        db.session.add(approval)
        db.session.flush()
        execution.approval_id = approval.id
    db.session.add(execution)
    log_bos_event(business.id, current.user_id, "automation_execution_recorded", "automation_execution", execution.id,
                   new={"status": status, "idempotency_key": idempotency_key})
    db.session.commit()
    return jsonify(execution={"id": str(execution.id), "status": status, "result": result,
                              "duplicate": False, "prohibited_actions_blocked": True}), 201


@phase15_blueprint.get("/phase15/automation-executions")
def automation_executions():
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    rows = db.session.query(AutomationExecution).filter_by(business_id=business.id).order_by(
        AutomationExecution.created_at.desc()
    ).limit(100).all()
    return jsonify(executions=[{
        "id": str(r.id), "rule_id": str(r.rule_id) if r.rule_id else None,
        "status": r.status, "requested_action": r.requested_action,
        "permission_checks": r.permission_checks,
        "approval_id": str(r.approval_id) if r.approval_id else None,
        "result": r.result, "retry_count": r.retry_count,
        "created_at": r.created_at.isoformat(),
    } for r in rows])


@phase15_blueprint.post("/phase15/monitor")
def monitor():
    data, error = _body()
    if error:
        return error
    current, business, error = get_authorized_business(data.get("business_id"))
    if error:
        return error
    now = datetime.now(timezone.utc)
    overdue_tasks = db.session.query(BOSTask).filter(
        BOSTask.business_id == business.id,
        BOSTask.status.notin_(["completed", "cancelled"]),
        BOSTask.due_at.is_not(None),
        BOSTask.due_at < now,
    ).all()
    existing_titles = {
        row.title for row in db.session.query(AutopilotAlert).filter_by(
            business_id=business.id, status="open"
        ).all()
    }
    created = 0
    for task in overdue_tasks[:25]:
        title = f"Overdue task: {task.title}"
        if title in existing_titles:
            continue
        db.session.add(AutopilotAlert(
            business_id=business.id, severity="high", category="operations",
            title=title, description="A monitored operational task is overdue.",
            evidence={"task_id": str(task.id), "due_at": task.due_at.isoformat()},
        ))
        created += 1
    log_bos_event(business.id, current.user_id, "autopilot_monitor_run", "autopilot_monitor", None,
                   new={"overdue_tasks": len(overdue_tasks), "alerts_created": created})
    db.session.commit()
    return jsonify(monitor={"overdue_tasks": len(overdue_tasks), "alerts_created": created})


@phase15_blueprint.get("/phase15/alerts")
def alerts():
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    rows = db.session.query(AutopilotAlert).filter_by(business_id=business.id).order_by(
        AutopilotAlert.created_at.desc()
    ).limit(100).all()
    return jsonify(alerts=[{
        "id": str(r.id), "severity": r.severity, "category": r.category,
        "title": r.title, "description": r.description, "evidence": r.evidence,
        "status": r.status, "created_at": r.created_at.isoformat(),
    } for r in rows])
