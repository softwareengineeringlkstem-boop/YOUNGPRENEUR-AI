"""Phase 17 Legacy Vault and Business Succession APIs."""

import uuid
from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify, request
from sqlalchemy import or_

from ..bos.models import BOSDocument
from ..bos.policies import get_authorized_business, log_bos_event
from ..extensions import db
from ..ownership.models import BusinessShareholder
from .models import (
    LegacyVault, LegacyDocument, LegacyKnowledgeEntry, LegacyKnowledgeDependency,
    LegacyMilestone, FounderLegacyProfile, SuccessionPlan, SuccessionCandidate,
    OwnershipSuccessionScenario, KeyPersonRisk, ContinuityPlan, BackupRecord,
    EmergencyAccessRequest, LegacyReadinessSnapshot,
)

legacy_blueprint = Blueprint("legacy", __name__)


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
    if value in (None, ""):
        return None, None
    if not isinstance(value, str):
        return None, f"{field} must be ISO-8601"
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed, None
    except ValueError:
        return None, f"{field} must be ISO-8601"


def _error(code, message, status):
    return jsonify(error={"code": code, "message": message}), status


@legacy_blueprint.get("/legacy/dashboard")
def dashboard():
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    documents = db.session.query(LegacyDocument).filter_by(business_id=business.id).all()
    knowledge = db.session.query(LegacyKnowledgeEntry).filter_by(business_id=business.id).all()
    plans = db.session.query(SuccessionPlan).filter_by(business_id=business.id).all()
    candidates = db.session.query(SuccessionCandidate).filter_by(business_id=business.id).all()
    risks = db.session.query(KeyPersonRisk).filter_by(business_id=business.id).all()
    continuity = db.session.query(ContinuityPlan).filter_by(business_id=business.id).count()
    backup = db.session.query(BackupRecord).filter_by(business_id=business.id).order_by(BackupRecord.backup_at.desc()).first()
    emergency = db.session.query(EmergencyAccessRequest).filter_by(business_id=business.id).count()
    now = datetime.now(timezone.utc)
    return jsonify(dashboard={
        "protected_records": len(documents),
        "archived_documents": sum(r.status == "archived" for r in documents),
        "knowledge_entries": len(knowledge),
        "milestones": db.session.query(LegacyMilestone).filter_by(business_id=business.id).count(),
        "succession_plans": len(plans),
        "active_candidates": sum(r.consent_status == "consented" for r in candidates),
        "critical_positions_without_successors": sum(
            r.criticality == "critical" and r.status not in {"archived", "completed"}
            and not db.session.query(SuccessionCandidate).filter_by(plan_id=r.id).first()
            for r in plans
        ),
        "key_person_dependencies": len(risks),
        "critical_key_person_risks": sum(r.risk_level == "critical" for r in risks),
        "continuity_plans": continuity,
        "emergency_access_requests": emergency,
        "last_verified_backup": backup.verified_at.isoformat() if backup and backup.verification_status == "verified" and backup.verified_at else None,
        "review_due_documents": sum(r.review_date is not None and r.review_date.replace(
            tzinfo=timezone.utc if r.review_date.tzinfo is None else r.review_date.tzinfo
        ) <= now for r in documents),
        "readiness": "not_assessed",
    })


@legacy_blueprint.route("/legacy/vaults", methods=["GET", "POST"])
def vaults():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(LegacyVault).filter_by(business_id=business.id, status="active").all()
        return jsonify(vaults=[{
            "id": str(r.id), "name": r.name, "description": r.description,
            "retention_policy": r.retention_policy,
            "document_count": db.session.query(LegacyDocument).filter_by(vault_id=r.id).count(),
        } for r in rows])
    name, issue = _text(data.get("name"), "name")
    if issue:
        return _error("VALIDATION_ERROR", issue, 400)
    retention = data.get("retention_policy", {})
    if not isinstance(retention, dict):
        return _error("VALIDATION_ERROR", "retention_policy must be a JSON object", 400)
    if db.session.query(LegacyVault).filter_by(business_id=business.id, name=name).first():
        return _error("CONFLICT", "Vault name already exists", 409)
    row = LegacyVault(
        business_id=business.id, name=name,
        description=str(data.get("description") or "")[:8000] or None,
        retention_policy=retention, created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "legacy_vault_created", "legacy_vault", row.id)
    db.session.commit()
    return jsonify(vault={"id": str(row.id), "name": row.name, "status": row.status}), 201


@legacy_blueprint.route("/legacy/documents", methods=["GET", "POST"])
def documents():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(LegacyDocument).filter_by(business_id=business.id).order_by(LegacyDocument.created_at.desc()).all()
        return jsonify(documents=[{
            "id": str(r.id), "vault_id": str(r.vault_id), "reference": r.reference,
            "title": r.title, "category": r.category,
            "confidentiality": r.confidentiality, "status": r.status,
            "legal_hold": r.legal_hold,
        } for r in rows])
    vault_id = _uuid(data.get("vault_id"))
    vault = db.session.query(LegacyVault).filter_by(id=vault_id, business_id=business.id, status="active").first() if vault_id else None
    if not vault:
        return _error("NOT_FOUND", "Vault not found", 404)
    title, issue = _text(data.get("title"), "title")
    reference, issue2 = _text(data.get("reference"), "reference", 64)
    category, issue3 = _text(data.get("category"), "category", 64)
    if issue or issue2 or issue3:
        return _error("VALIDATION_ERROR", issue or issue2 or issue3, 400)
    confidentiality = data.get("confidentiality", "internal")
    if confidentiality not in {"public", "internal", "confidential", "highly_confidential"}:
        return _error("VALIDATION_ERROR", "Invalid confidentiality level", 400)
    review_date, issue4 = _datetime(data.get("review_date"), "review_date")
    expiry_date, issue5 = _datetime(data.get("expiry_date"), "expiry_date")
    if issue4 or issue5:
        return _error("VALIDATION_ERROR", issue4 or issue5, 400)
    bos_id = _uuid(data.get("bos_document_id")) if data.get("bos_document_id") else None
    if bos_id:
        bos_document = db.session.query(BOSDocument).filter_by(id=bos_id, business_id=business.id).first()
        if not bos_document:
            return _error("VALIDATION_ERROR", "bos_document_id must reference a document in this business", 400)
    row = LegacyDocument(
        vault_id=vault.id, business_id=business.id, bos_document_id=bos_id,
        reference=reference, title=title, category=category,
        confidentiality=confidentiality, review_date=review_date, expiry_date=expiry_date,
        metadata_json=data.get("metadata", {}) if isinstance(data.get("metadata", {}), dict) else {},
        created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "legacy_document_registered", "legacy_document", row.id,
                   metadata={"confidentiality": confidentiality, "bos_document_id": str(bos_id) if bos_id else None})
    db.session.commit()
    return jsonify(document={"id": str(row.id), "reference": row.reference, "status": row.status}), 201


@legacy_blueprint.route("/legacy/knowledge", methods=["GET", "POST"])
def knowledge():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(LegacyKnowledgeEntry).filter_by(business_id=business.id).all()
        return jsonify(knowledge=[{
            "id": str(r.id), "title": r.title, "category": r.category,
            "importance": r.importance, "confidentiality": r.confidentiality,
            "transfer_status": r.transfer_status,
        } for r in rows])
    title, issue = _text(data.get("title"), "title")
    description, issue2 = _text(data.get("description"), "description", 8000)
    category, issue3 = _text(data.get("category"), "category", 64)
    if issue or issue2 or issue3:
        return _error("VALIDATION_ERROR", issue or issue2 or issue3, 400)
    if data.get("importance", "normal") not in {"low", "normal", "high", "critical"}:
        return _error("VALIDATION_ERROR", "Invalid importance level", 400)
    owner_id = _uuid(data.get("owner_user_id")) if data.get("owner_user_id") else None
    sources = data.get("source_references", [])
    if not isinstance(sources, list):
        return _error("VALIDATION_ERROR", "source_references must be a list", 400)
    row = LegacyKnowledgeEntry(
        business_id=business.id, title=title, description=description,
        category=category, owner_user_id=owner_id,
        importance=data.get("importance", "normal"),
        confidentiality=data.get("confidentiality", "internal"),
        source_references=sources, created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "legacy_knowledge_created", "legacy_knowledge", row.id)
    db.session.commit()
    return jsonify(knowledge={"id": str(row.id), "title": row.title, "transfer_status": row.transfer_status}), 201


@legacy_blueprint.route("/legacy/knowledge/dependencies", methods=["GET", "POST"])
def knowledge_dependencies():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(LegacyKnowledgeDependency).filter_by(business_id=business.id).all()
        return jsonify(dependencies=[{
            "id": str(r.id), "area": r.area, "documentation_status": r.documentation_status,
            "backup_count": r.backup_count, "business_impact": r.business_impact,
            "mitigation": r.mitigation,
        } for r in rows])
    area, issue = _text(data.get("area"), "area")
    if issue:
        return _error("VALIDATION_ERROR", issue, 400)
    if not isinstance(data.get("backup_count", 0), int) or data.get("backup_count", 0) < 0:
        return _error("VALIDATION_ERROR", "backup_count must be a non-negative integer", 400)
    row = LegacyKnowledgeDependency(
        business_id=business.id, area=area,
        knowledge_entry_id=_uuid(data.get("knowledge_entry_id")) if data.get("knowledge_entry_id") else None,
        responsible_user_id=_uuid(data.get("responsible_user_id")) if data.get("responsible_user_id") else None,
        documentation_status=data.get("documentation_status", "missing"),
        backup_count=data["backup_count"],
        business_impact=data.get("business_impact", "high"),
        mitigation=str(data.get("mitigation") or "")[:8000] or None,
        created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "legacy_knowledge_dependency_created", "legacy_knowledge_dependency", row.id)
    db.session.commit()
    return jsonify(dependency={"id": str(row.id), "area": row.area}), 201


@legacy_blueprint.route("/legacy/milestones", methods=["GET", "POST"])
def milestones():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(LegacyMilestone).filter_by(business_id=business.id).order_by(LegacyMilestone.event_date.asc()).all()
        return jsonify(milestones=[{
            "id": str(r.id), "title": r.title, "category": r.category,
            "event_date": r.event_date.isoformat(), "description": r.description,
            "verified": r.verified,
        } for r in rows])
    title, issue = _text(data.get("title"), "title")
    category, issue2 = _text(data.get("category"), "category", 64)
    event_date, issue3 = _datetime(data.get("event_date"), "event_date")
    if issue or issue2 or issue3 or not event_date:
        return _error("VALIDATION_ERROR", issue or issue2 or issue3 or "event_date is required", 400)
    row = LegacyMilestone(
        business_id=business.id, title=title, category=category,
        event_date=event_date, description=str(data.get("description") or "")[:8000] or None,
        source_references=data.get("source_references", []) if isinstance(data.get("source_references", []), list) else [],
        created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "legacy_milestone_created", "legacy_milestone", row.id)
    db.session.commit()
    return jsonify(milestone={"id": str(row.id), "title": row.title, "verified": row.verified}), 201


@legacy_blueprint.route("/legacy/founder", methods=["GET", "PUT"])
def founder():
    data = request.get_json(silent=True) if request.method == "PUT" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "PUT")
    if error:
        return error
    row = db.session.query(FounderLegacyProfile).filter_by(business_id=business.id).first()
    if request.method == "GET":
        if not row:
            return jsonify(founder=None)
        return jsonify(founder={
            "display_name": row.display_name, "founding_story": row.founding_story,
            "vision": row.vision, "principles": row.principles,
            "lessons": row.lessons, "status": row.status,
        })
    name, issue = _text(data.get("display_name"), "display_name")
    if issue:
        return _error("VALIDATION_ERROR", issue, 400)
    if not row:
        row = FounderLegacyProfile(
            business_id=business.id, display_name=name,
            created_by_user_id=current.user_id,
        )
        db.session.add(row)
        db.session.flush()
    row.display_name = name
    row.founding_story = str(data.get("founding_story") or "")[:8000] or None
    row.vision = str(data.get("vision") or "")[:8000] or None
    row.principles = data.get("principles", []) if isinstance(data.get("principles", []), list) else []
    row.lessons = data.get("lessons", []) if isinstance(data.get("lessons", []), list) else []
    log_bos_event(business.id, current.user_id, "founder_legacy_updated", "founder_legacy", row.id)
    db.session.commit()
    return jsonify(founder={"display_name": row.display_name, "status": row.status})


@legacy_blueprint.route("/legacy/succession/plans", methods=["GET", "POST"])
def succession_plans():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(SuccessionPlan).filter_by(business_id=business.id).order_by(SuccessionPlan.created_at.desc()).all()
        return jsonify(plans=[{
            "id": str(r.id), "name": r.name, "position": r.position,
            "priority": r.priority, "criticality": r.criticality,
            "readiness_status": r.readiness_status, "status": r.status,
            "candidate_count": db.session.query(SuccessionCandidate).filter_by(plan_id=r.id).count(),
        } for r in rows])
    name, issue = _text(data.get("name"), "name")
    position, issue2 = _text(data.get("position"), "position")
    if issue or issue2:
        return _error("VALIDATION_ERROR", issue or issue2, 400)
    transition_at, issue3 = _datetime(data.get("planned_transition_at"), "planned_transition_at")
    review_at, issue4 = _datetime(data.get("review_date"), "review_date")
    if issue3 or issue4:
        return _error("VALIDATION_ERROR", issue3 or issue4, 400)
    if db.session.query(SuccessionPlan).filter_by(business_id=business.id, name=name).first():
        return _error("CONFLICT", "Succession plan name already exists", 409)
    row = SuccessionPlan(
        business_id=business.id, name=name, position=position,
        current_holder_user_id=_uuid(data.get("current_holder_user_id")) if data.get("current_holder_user_id") else None,
        department_id=_uuid(data.get("department_id")) if data.get("department_id") else None,
        priority=data.get("priority", "normal"), criticality=data.get("criticality", "medium"),
        reason=str(data.get("reason") or "")[:8000] or None,
        planned_transition_at=transition_at, review_date=review_at,
        created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "succession_plan_created", "succession_plan", row.id)
    db.session.commit()
    return jsonify(plan={"id": str(row.id), "name": row.name, "status": row.status}), 201


@legacy_blueprint.post("/legacy/succession/plans/<plan_id>/candidates")
def succession_candidate(plan_id):
    data, error = _body()
    if error:
        return error
    pid = _uuid(plan_id)
    plan = db.session.query(SuccessionPlan).filter_by(id=pid).first() if pid else None
    if not plan:
        return _error("NOT_FOUND", "Succession plan not found", 404)
    current, business, error = get_authorized_business(plan.business_id, edit=True)
    if error:
        return error
    if plan.business_id != business.id:
        return _error("NOT_FOUND", "Succession plan not found", 404)
    readiness = data.get("readiness_status", "not_assessed")
    if readiness not in {"not_assessed", "long_term", "developing", "nearly_ready", "ready", "emergency_interim"}:
        return _error("VALIDATION_ERROR", "Invalid readiness status", 400)
    assessment = data.get("assessment", {})
    gaps = data.get("development_gaps", [])
    if not isinstance(assessment, dict) or not isinstance(gaps, list):
        return _error("VALIDATION_ERROR", "assessment must be an object and development_gaps a list", 400)
    row = SuccessionCandidate(
        plan_id=plan.id, business_id=business.id,
        candidate_user_id=_uuid(data.get("candidate_user_id")) if data.get("candidate_user_id") else None,
        employee_id=_uuid(data.get("employee_id")) if data.get("employee_id") else None,
        readiness_status=readiness, assessment=assessment,
        development_gaps=gaps, consent_status=data.get("consent_status", "pending"),
        created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "succession_candidate_added", "succession_candidate", row.id)
    db.session.commit()
    return jsonify(candidate={"id": str(row.id), "readiness_status": row.readiness_status}), 201


@legacy_blueprint.post("/legacy/succession/plans/<plan_id>/approve")
def approve_succession(plan_id):
    data, error = _body()
    if error:
        return error
    pid = _uuid(plan_id)
    row = db.session.query(SuccessionPlan).filter_by(id=pid).first() if pid else None
    if not row:
        return _error("NOT_FOUND", "Succession plan not found", 404)
    current, business, error = get_authorized_business(row.business_id, edit=True)
    if error:
        return error
    if row.created_by_user_id == current.user_id:
        return _error("FORBIDDEN", "Segregation of duties prevents self-approval", 403)
    if row.status not in {"draft", "under_review", "pending_approval"}:
        return _error("CONFLICT", "Succession plan cannot be approved in this status", 409)
    row.status = "approved"
    row.approved_by_user_id = current.user_id
    row.approved_at = datetime.now(timezone.utc)
    log_bos_event(business.id, current.user_id, "succession_plan_approved", "succession_plan", row.id)
    db.session.commit()
    return jsonify(plan={"id": str(row.id), "status": row.status})


@legacy_blueprint.route("/legacy/ownership-scenarios", methods=["GET", "POST"])
def ownership_scenarios():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(OwnershipSuccessionScenario).filter_by(business_id=business.id).all()
        return jsonify(scenarios=[{
            "id": str(r.id), "title": r.title, "scenario_type": r.scenario_type,
            "status": r.status, "legal_review_status": r.legal_review_status,
            "tax_review_status": r.tax_review_status,
            "authoritative_shareholders": [{
                "display_name": s.display_name,
                "ownership_percentage": str(s.ownership_percentage),
                "status": s.status,
            } for s in db.session.query(BusinessShareholder).filter_by(business_id=business.id).all()],
        } for r in rows])
    title, issue = _text(data.get("title"), "title")
    scenario_type, issue2 = _text(data.get("scenario_type"), "scenario_type", 48)
    if issue or issue2:
        return _error("VALIDATION_ERROR", issue or issue2, 400)
    proposed = data.get("proposed_structure", {})
    if not isinstance(proposed, dict):
        return _error("VALIDATION_ERROR", "proposed_structure must be a JSON object", 400)
    row = OwnershipSuccessionScenario(
        business_id=business.id, title=title, scenario_type=scenario_type,
        proposed_structure=proposed, created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "ownership_succession_scenario_created", "ownership_succession_scenario", row.id,
                   new={"legal_effect": "planning_only", "no_ownership_transfer": True})
    db.session.commit()
    return jsonify(scenario={"id": str(row.id), "title": row.title,
                             "status": row.status,
                             "planning_only": True,
                             "disclaimer": "No shares or legal ownership records have been changed."}), 201


@legacy_blueprint.route("/legacy/key-person-risks", methods=["GET", "POST"])
def key_person_risks():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(KeyPersonRisk).filter_by(business_id=business.id).all()
        return jsonify(risks=[{
            "id": str(r.id), "business_function": r.business_function,
            "criticality": r.criticality, "availability_risk": r.availability_risk,
            "documentation_status": r.documentation_status, "backup_count": r.backup_count,
            "risk_level": r.risk_level, "mitigation": r.mitigation,
        } for r in rows])
    function, issue = _text(data.get("business_function"), "business_function")
    if issue:
        return _error("VALIDATION_ERROR", issue, 400)
    criticality = data.get("criticality", "medium")
    availability = data.get("availability_risk", "medium")
    if criticality not in {"low", "medium", "high", "critical"} or availability not in {"low", "medium", "high", "critical"}:
        return _error("VALIDATION_ERROR", "Invalid criticality or availability risk", 400)
    backup_count = data.get("backup_count", 0)
    if not isinstance(backup_count, int) or backup_count < 0:
        return _error("VALIDATION_ERROR", "backup_count must be a non-negative integer", 400)
    scores = {"low": 1, "medium": 2, "high": 3, "critical": 4}
    total = scores[criticality] + scores[availability] - min(backup_count, 2)
    level = "critical" if total >= 7 else "high" if total >= 5 else "moderate" if total >= 3 else "low"
    row = KeyPersonRisk(
        business_id=business.id, business_function=function,
        responsible_user_id=_uuid(data.get("responsible_user_id")) if data.get("responsible_user_id") else None,
        criticality=criticality, availability_risk=availability,
        documentation_status=data.get("documentation_status", "missing"),
        backup_count=backup_count, risk_level=level,
        mitigation=str(data.get("mitigation") or "")[:8000] or None,
        created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "key_person_risk_assessed", "legacy_key_person_risk", row.id,
                   metadata={"formula": "criticality + availability - min(backup_count, 2)", "risk_level": level})
    db.session.commit()
    return jsonify(risk={"id": str(row.id), "business_function": row.business_function,
                         "risk_level": row.risk_level,
                         "formula": "criticality + availability - min(backup_count, 2)"}), 201


@legacy_blueprint.route("/legacy/continuity/plans", methods=["GET", "POST"])
def continuity_plans():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(ContinuityPlan).filter_by(business_id=business.id).all()
        return jsonify(plans=[{
            "id": str(r.id), "name": r.name, "scope": r.scope,
            "status": r.status, "last_tested_at": r.last_tested_at.isoformat() if r.last_tested_at else None,
        } for r in rows])
    name, issue = _text(data.get("name"), "name")
    if issue:
        return _error("VALIDATION_ERROR", issue, 400)
    processes = data.get("critical_processes", [])
    objectives = data.get("recovery_objectives", {})
    if not isinstance(processes, list) or not isinstance(objectives, dict):
        return _error("VALIDATION_ERROR", "critical_processes must be a list and recovery_objectives an object", 400)
    row = ContinuityPlan(
        business_id=business.id, name=name,
        scope=str(data.get("scope") or "")[:8000] or None,
        critical_processes=processes, recovery_objectives=objectives,
        created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "continuity_plan_created", "legacy_continuity_plan", row.id)
    db.session.commit()
    return jsonify(plan={"id": str(row.id), "name": row.name, "status": row.status}), 201


@legacy_blueprint.route("/legacy/backups", methods=["GET", "POST"])
def backups():
    data = request.get_json(silent=True) if request.method == "POST" else {}
    business_id = request.args.get("business_id") if request.method == "GET" else (data or {}).get("business_id")
    current, business, error = get_authorized_business(business_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(BackupRecord).filter_by(business_id=business.id).order_by(BackupRecord.backup_at.desc()).all()
        return jsonify(backups=[{
            "id": str(r.id), "reference": r.reference, "system_name": r.system_name,
            "backup_at": r.backup_at.isoformat(),
            "verification_status": r.verification_status,
            "verified_at": r.verified_at.isoformat() if r.verified_at else None,
        } for r in rows])
    reference, issue = _text(data.get("reference"), "reference", 64)
    system_name, issue2 = _text(data.get("system_name"), "system_name")
    backup_at, issue3 = _datetime(data.get("backup_at"), "backup_at")
    if issue or issue2 or issue3 or not backup_at:
        return _error("VALIDATION_ERROR", issue or issue2 or issue3 or "backup_at is required", 400)
    evidence = data.get("evidence", {})
    if not isinstance(evidence, dict):
        return _error("VALIDATION_ERROR", "evidence must be a JSON object", 400)
    row = BackupRecord(
        business_id=business.id, reference=reference, system_name=system_name,
        backup_at=backup_at, evidence=evidence, created_by_user_id=current.user_id,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "backup_record_created", "legacy_backup_record", row.id)
    db.session.commit()
    return jsonify(backup={"id": str(row.id), "reference": row.reference,
                           "verification_status": row.verification_status}), 201


@legacy_blueprint.post("/legacy/backups/<backup_id>/verify")
def verify_backup(backup_id):
    data, error = _body()
    if error:
        return error
    bid = _uuid(backup_id)
    row = db.session.query(BackupRecord).filter_by(id=bid).first() if bid else None
    if not row:
        return _error("NOT_FOUND", "Backup record not found", 404)
    current, business, error = get_authorized_business(row.business_id, edit=True)
    if error:
        return error
    evidence = data.get("evidence", {})
    if not isinstance(evidence, dict):
        return _error("VALIDATION_ERROR", "evidence must be a JSON object", 400)
    row.verification_status = "verified"
    row.verified_at = datetime.now(timezone.utc)
    row.verified_by_user_id = current.user_id
    row.evidence = evidence
    log_bos_event(business.id, current.user_id, "backup_verified", "legacy_backup_record", row.id)
    db.session.commit()
    return jsonify(backup={"id": str(row.id), "verification_status": row.verification_status})


@legacy_blueprint.post("/legacy/emergency/requests")
def emergency_request():
    data, error = _body()
    if error:
        return error
    current, business, error = get_authorized_business(data.get("business_id"))
    if error:
        return error
    reason, issue = _text(data.get("reason"), "reason", 8000)
    scope = data.get("requested_scope", {})
    if issue or not isinstance(scope, dict):
        return _error("VALIDATION_ERROR", issue or "requested_scope must be a JSON object", 400)
    row = EmergencyAccessRequest(
        business_id=business.id, requester_user_id=current.user_id,
        requested_scope=scope, reason=reason,
    )
    db.session.add(row)
    db.session.flush()
    log_bos_event(business.id, current.user_id, "emergency_access_requested", "legacy_emergency_access_request", row.id)
    db.session.commit()
    return jsonify(request={"id": str(row.id), "status": row.status}), 201


@legacy_blueprint.post("/legacy/emergency/requests/<request_id>/approve")
def approve_emergency(request_id):
    data, error = _body()
    if error:
        return error
    rid = _uuid(request_id)
    row = db.session.query(EmergencyAccessRequest).filter_by(id=rid).first() if rid else None
    if not row:
        return _error("NOT_FOUND", "Emergency access request not found", 404)
    current, business, error = get_authorized_business(row.business_id)
    if error:
        return error
    if row.requester_user_id == current.user_id:
        return _error("FORBIDDEN", "Segregation of duties prevents self-approval", 403)
    if row.status != "pending":
        return _error("CONFLICT", "Emergency access request has already been decided", 409)
    minutes = data.get("expires_in_minutes", 30)
    if not isinstance(minutes, int) or minutes < 5 or minutes > 240:
        return _error("VALIDATION_ERROR", "expires_in_minutes must be from 5 to 240", 400)
    row.status = "approved"
    row.approved_by_user_id = current.user_id
    row.expires_at = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    log_bos_event(business.id, current.user_id, "emergency_access_approved", "legacy_emergency_access_request", row.id,
                   metadata={"expires_in_minutes": minutes})
    db.session.commit()
    return jsonify(request={"id": str(row.id), "status": row.status,
                            "expires_at": row.expires_at.isoformat()})


@legacy_blueprint.post("/legacy/emergency/requests/<request_id>/activate")
def activate_emergency(request_id):
    data, error = _body()
    if error:
        return error
    rid = _uuid(request_id)
    row = db.session.query(EmergencyAccessRequest).filter_by(id=rid).first() if rid else None
    if not row:
        return _error("NOT_FOUND", "Emergency access request not found", 404)
    current, business, error = get_authorized_business(row.business_id)
    if error:
        return error
    if row.requester_user_id != current.user_id:
        return _error("FORBIDDEN", "Only the requester can activate an approved grant", 403)
    if row.status != "approved" or not row.expires_at:
        return _error("CONFLICT", "Emergency access has not been approved", 409)
    expires_at = row.expires_at.replace(tzinfo=timezone.utc if row.expires_at.tzinfo is None else row.expires_at.tzinfo)
    if expires_at <= datetime.now(timezone.utc):
        row.status = "expired"
        db.session.commit()
        return _error("CONFLICT", "Emergency access approval has expired", 409)
    row.status = "active"
    row.activated_at = datetime.now(timezone.utc)
    log_bos_event(business.id, current.user_id, "emergency_access_activated", "legacy_emergency_access_request", row.id)
    db.session.commit()
    return jsonify(request={"id": str(row.id), "status": row.status,
                            "expires_at": row.expires_at.isoformat(),
                            "scope": row.requested_scope})


@legacy_blueprint.post("/legacy/emergency/grants/<grant_id>/revoke")
def revoke_emergency(grant_id):
    data, error = _body()
    if error:
        return error
    gid = _uuid(grant_id)
    row = db.session.query(EmergencyAccessRequest).filter_by(id=gid).first() if gid else None
    if not row:
        return _error("NOT_FOUND", "Emergency access grant not found", 404)
    current, business, error = get_authorized_business(row.business_id, edit=True)
    if error:
        return error
    row.status = "revoked"
    row.revoked_at = datetime.now(timezone.utc)
    log_bos_event(business.id, current.user_id, "emergency_access_revoked", "legacy_emergency_access_request", row.id)
    db.session.commit()
    return jsonify(request={"id": str(row.id), "status": row.status})


@legacy_blueprint.get("/legacy/readiness")
def readiness():
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    knowledge = db.session.query(LegacyKnowledgeEntry).filter_by(business_id=business.id).count()
    plans = db.session.query(SuccessionPlan).filter_by(business_id=business.id).count()
    continuity = db.session.query(ContinuityPlan).filter_by(business_id=business.id).count()
    verified_backups = db.session.query(BackupRecord).filter_by(
        business_id=business.id, verification_status="verified"
    ).count()
    critical_risks = db.session.query(KeyPersonRisk).filter_by(
        business_id=business.id, risk_level="critical"
    ).count()
    indicators = {
        "knowledge": {"score": 100 if knowledge else 0, "source": "legacy_knowledge_entries"},
        "succession": {"score": 100 if plans else 0, "source": "succession_plans"},
        "continuity": {"score": 100 if continuity else 0, "source": "legacy_continuity_plans"},
        "backup": {"score": 100 if verified_backups else 0, "source": "legacy_backup_records"},
        "key_person_risk": {"score": max(0, 100 - critical_risks * 25), "source": "legacy_key_person_risks"},
    }
    missing = [name for name, value in indicators.items() if value["score"] == 0]
    score = round(sum(value["score"] for value in indicators.values()) / len(indicators))
    overall = "healthy" if score >= 80 else "needs_attention" if score >= 60 else "at_risk" if score >= 40 else "critical"
    snapshot = LegacyReadinessSnapshot(
        business_id=business.id, overall_status=overall, score=score,
        indicators=indicators, missing_data=missing,
    )
    db.session.add(snapshot)
    db.session.commit()
    return jsonify(readiness={
        "overall_status": overall, "score": score,
        "indicators": indicators, "missing_data": missing,
        "formula": "Equal-weight average of five available readiness indicators",
    })


@legacy_blueprint.get("/legacy/audit")
def audit():
    current, business, error = get_authorized_business(request.args.get("business_id"))
    if error:
        return error
    from ..bos.models import BOSAuditEvent
    rows = db.session.query(BOSAuditEvent).filter(
        BOSAuditEvent.business_id == business.id,
        or_(
            BOSAuditEvent.event_type.ilike("legacy_%"),
            BOSAuditEvent.event_type.ilike("succession_%"),
            BOSAuditEvent.event_type.ilike("founder_%"),
            BOSAuditEvent.event_type.ilike("emergency_%"),
            BOSAuditEvent.event_type.ilike("backup_%"),
            BOSAuditEvent.event_type.ilike("continuity_%"),
            BOSAuditEvent.event_type.ilike("key_person_%"),
            BOSAuditEvent.event_type.ilike("ownership_succession_%"),
        )
    ).order_by(BOSAuditEvent.created_at.desc()).limit(100).all()
    return jsonify(audit=[{
        "id": str(r.id), "event_type": r.event_type, "resource_type": r.resource_type,
        "resource_id": str(r.resource_id) if r.resource_id else None,
        "created_at": r.created_at.isoformat(), "metadata": r.metadata_json,
    } for r in rows])
