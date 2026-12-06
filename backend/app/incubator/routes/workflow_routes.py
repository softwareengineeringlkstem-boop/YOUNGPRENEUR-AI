"""Project-scoped incubation tasks, stages, model canvas, experiments and evidence."""

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from math import ceil

from flask import jsonify, request

from ...extensions import db
from ...auth.session_service import get_current_session
from ..models import (IncubationBusinessModel, IncubationBusinessModelVersion,
                      IncubationDocument, IncubationEvidence, IncubationExperiment,
                      IncubationProject, IncubationProjectStageHistory,
                      IncubationRisk, IncubationStartupCost, IncubationRevenueScenario,
                      IncubationTask, IncubationIdea, IncubationEvaluation,
                      IncubationDocumentVersion)
from ..policies import get_project, valid_session_required
from . import incubator_blueprint
from .common import (PROJECT_STAGES, TASK_STATUSES, authorized_project,
                     body_or_error, bounded_text, log_activity, valid_uuid)

CANVAS_KEYS = ("customer_segments", "value_propositions", "channels", "customer_relationships",
               "revenue_streams", "key_resources", "key_activities", "key_partnerships", "cost_structure")


def require_object(value, name, maximum=50):
    if not isinstance(value, dict):
        return f"{name} must be an object"
    for key, items in value.items():
        if key not in CANVAS_KEYS or not isinstance(items, list) or len(items) > maximum or any(not isinstance(item, str) or len(item) > 500 for item in items):
            return f"{name} must contain lists of up to {maximum} short text entries for valid canvas sections"
    return None


@incubator_blueprint.get("/incubator/projects/<project_id>/stages")
@valid_session_required
def list_stages(project_id):
    current, project, role, error = authorized_project(project_id)
    if error:
        return error
    history = db.session.query(IncubationProjectStageHistory).filter_by(project_id=project.id).order_by(IncubationProjectStageHistory.created_at.asc()).all()
    return jsonify(current_stage=project.current_stage, stages=[{"code": code, "position": position,
                   "current": code == project.current_stage,
                   "history": [{"action": item.action, "note": item.note, "created_at": item.created_at.isoformat()}
                               for item in history if item.to_stage == code]}
                  for position, code in enumerate(PROJECT_STAGES, 1)])


@incubator_blueprint.post("/incubator/projects/<project_id>/stages/<stage_id>/complete")
@valid_session_required
def complete_stage(project_id, stage_id):
    current, project, role, error = authorized_project(project_id, edit=True)
    if error:
        return error
    if stage_id not in PROJECT_STAGES or stage_id != project.current_stage:
        return jsonify(error={"code": "CONFLICT", "message": "Only the current stage can be completed"}), 409
    stage_index = PROJECT_STAGES.index(stage_id)
    if stage_index >= len(PROJECT_STAGES) - 1:
        return jsonify(error={"code": "CONFLICT", "message": "The final stage cannot advance further"}), 409
    blockers = []
    idea = db.session.get(IncubationIdea, project.idea_id) if project.idea_id else None
    if stage_id == "idea_discovery" and (not idea or not idea.problem or not idea.proposed_solution):
        blockers.append("Add an idea with both a problem and proposed solution.")
    elif stage_id == "initial_screening":
        count = db.session.query(IncubationEvaluation).filter_by(idea_id=project.idea_id).count() if project.idea_id else 0
        if not count:
            blockers.append("Complete an idea evaluation.")
    elif stage_id == "customer_discovery":
        count = db.session.query(IncubationEvidence).filter_by(project_id=project.id, category="customer_feedback").count()
        if not count:
            blockers.append("Add customer feedback evidence.")
    elif stage_id == "market_research":
        count = db.session.query(IncubationEvidence).filter_by(project_id=project.id, category="market_research").count()
        if not count:
            blockers.append("Add market research evidence.")
    elif stage_id == "business_model":
        model = db.session.query(IncubationBusinessModel).filter_by(project_id=project.id).first()
        if not model or any(not model.canvas.get(key) for key in CANVAS_KEYS):
            blockers.append("Complete all nine Business Model Canvas sections.")
    elif stage_id in {"business_planning", "mvp_planning"}:
        doc_type = "business_plan" if stage_id == "business_planning" else "mvp_plan"
        if not db.session.query(IncubationDocument).filter_by(project_id=project.id, document_type=doc_type, archived_at=None).first():
            blockers.append(f"Save a {doc_type.replace('_', ' ')} document.")
    elif stage_id == "validation":
        if not db.session.query(IncubationExperiment).filter(IncubationExperiment.project_id == project.id, IncubationExperiment.status == "completed", IncubationExperiment.results.isnot(None)).first():
            blockers.append("Complete an experiment and record its actual results.")
    elif stage_id == "launch_preparation":
        if not db.session.query(IncubationDocument).filter_by(project_id=project.id, document_type="readiness_assessment", archived_at=None).first():
            blockers.append("Record an internal launch readiness assessment.")
    if blockers:
        return jsonify(error={"code": "STAGE_REQUIREMENTS_INCOMPLETE", "message": "Stage requirements are not complete", "blockers": blockers}), 409
    body, error = body_or_error()
    if error:
        return error
    note, issue = bounded_text(body.get("note"), "note", 1000)
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    next_stage = PROJECT_STAGES[stage_index + 1]
    db.session.add(IncubationProjectStageHistory(project_id=project.id, actor_user_id=current.user_id,
                    from_stage=stage_id, to_stage=next_stage, action="advance", note=note))
    project.current_stage = next_stage
    log_activity(project.id, current.user_id, "stage_advanced", {"from": stage_id, "to": next_stage})
    db.session.commit()
    return jsonify(current_stage=next_stage)


@incubator_blueprint.post("/incubator/projects/<project_id>/stages/<stage_id>/reopen")
@valid_session_required
def reopen_stage(project_id, stage_id):
    current, project, role, error = authorized_project(project_id, edit=True)
    if error:
        return error
    if stage_id not in PROJECT_STAGES:
        return jsonify(error={"code": "NOT_FOUND", "message": "Stage not found"}), 404
    body, error = body_or_error()
    if error:
        return error
    note, issue = bounded_text(body.get("note"), "note", 1000, required=True)
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    previous = project.current_stage
    project.current_stage = stage_id
    db.session.add(IncubationProjectStageHistory(project_id=project.id, actor_user_id=current.user_id,
                    from_stage=previous, to_stage=stage_id, action="reopen", note=note))
    log_activity(project.id, current.user_id, "stage_reopened", {"from": previous, "to": stage_id})
    db.session.commit()
    return jsonify(current_stage=stage_id)


@incubator_blueprint.route("/incubator/projects/<project_id>/tasks", methods=["GET", "POST"])
@valid_session_required
def project_tasks(project_id):
    current, project, role, error = authorized_project(project_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(IncubationTask).filter_by(project_id=project.id).order_by(IncubationTask.due_at.asc().nullslast(), IncubationTask.created_at.desc()).limit(200).all()
        return jsonify(tasks=[serialize_task(task) for task in rows])
    body, error = body_or_error()
    if error:
        return error
    title, issue = bounded_text(body.get("title"), "title", 180, required=True)
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    source = body.get("source", "user")
    if source not in {"user", "ai_proposed"}:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Task source is invalid"}), 400
    task = IncubationTask(project_id=project.id, created_by_user_id=current.user_id, title=title,
                          description=body.get("description"), stage=body.get("stage", project.current_stage),
                          priority=body.get("priority", "medium"), status="proposed" if source == "ai_proposed" else "not_started",
                          source=source)
    if task.priority not in {"low", "medium", "high", "urgent"} or task.stage not in PROJECT_STAGES:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Priority or stage is invalid"}), 400
    if source == "ai_proposed":
        task.approved_at = None
    db.session.add(task)
    log_activity(project.id, current.user_id, "task_created" if source == "user" else "ai_task_proposed", {"title": title})
    db.session.commit()
    return jsonify(task=serialize_task(task)), 201


def serialize_task(task):
    return {"id": str(task.id), "project_id": str(task.project_id), "title": task.title,
            "description": task.description, "stage": task.stage, "priority": task.priority,
            "status": task.status, "source": task.source,
            "due_at": task.due_at.isoformat() if task.due_at else None,
            "completed_at": task.completed_at.isoformat() if task.completed_at else None}


@incubator_blueprint.patch("/incubator/tasks/<task_id>")
@valid_session_required
def update_task(task_id):
    current = get_current_session()
    task_uuid = valid_uuid(task_id)
    task = db.session.get(IncubationTask, task_uuid) if task_uuid else None
    project = db.session.get(IncubationProject, task.project_id) if task else None
    if not task or not project:
        return jsonify(error={"code": "NOT_FOUND", "message": "Task not found"}), 404
    project, role = get_project(project.id, current.user_id, edit=True)
    if not project:
        return jsonify(error={"code": "NOT_FOUND", "message": "Task not found"}), 404
    body, error = body_or_error()
    if error:
        return error
    if task.source == "ai_proposed" and task.status == "proposed":
        approval = body.get("approve")
        if approval is True:
            task.status = "not_started"
            task.approved_at = datetime.now(timezone.utc)
            log_activity(task.project_id, current.user_id, "ai_task_approved", {"task_id": str(task.id)})
        elif approval is False:
            task.status = "cancelled"
        else:
            return jsonify(error={"code": "CONFLICT", "message": "AI-proposed tasks require explicit approval or rejection"}), 409
    elif "status" in body:
        if body["status"] not in TASK_STATUSES - {"proposed"}:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Task status is invalid"}), 400
        task.status = body["status"]
        task.completed_at = datetime.now(timezone.utc) if task.status == "completed" else None
    if "title" in body:
        title, issue = bounded_text(body["title"], "title", 180, required=True)
        if issue:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
        task.title = title
    db.session.commit()
    return jsonify(task=serialize_task(task))


@incubator_blueprint.route("/incubator/projects/<project_id>/business-model", methods=["GET", "PUT"])
@valid_session_required
def business_model(project_id):
    from flask import request
    current, project, role, error = authorized_project(project_id, edit=request.method == "PUT")
    if error:
        return error
    model = db.session.query(IncubationBusinessModel).filter_by(project_id=project.id).first()
    if request.method == "GET":
        return jsonify(business_model={"canvas": model.canvas, "version": model.version} if model else {"canvas": {key: [] for key in CANVAS_KEYS}, "version": 0},
                       versions=[{"version": row.version, "created_at": row.created_at.isoformat()} for row in db.session.query(IncubationBusinessModelVersion).filter_by(project_id=project.id).order_by(IncubationBusinessModelVersion.version.desc()).limit(20).all()])
    body, error = body_or_error()
    if error:
        return error
    canvas = body.get("canvas")
    issue = require_object(canvas, "canvas")
    if issue or set(canvas) != set(CANVAS_KEYS):
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or "All nine canvas sections are required"}), 400
    for key in CANVAS_KEYS:
        if not isinstance(canvas[key], list) or len(canvas[key]) > 50 or any(not isinstance(item, str) or len(item) > 500 for item in canvas[key]):
            return jsonify(error={"code": "VALIDATION_ERROR", "message": f"{key} must contain up to 50 short text entries"}), 400
    version = (model.version + 1) if model else 1
    db.session.add(IncubationBusinessModelVersion(project_id=project.id, version=version, canvas=canvas, changed_by_user_id=current.user_id))
    if model:
        model.canvas = canvas
        model.version = version
        model.updated_by_user_id = current.user_id
    else:
        model = IncubationBusinessModel(project_id=project.id, version=version, canvas=canvas, updated_by_user_id=current.user_id)
        db.session.add(model)
    log_activity(project.id, current.user_id, "business_model_saved", {"version": version})
    db.session.commit()
    return jsonify(business_model={"canvas": model.canvas, "version": model.version})


@incubator_blueprint.route("/incubator/projects/<project_id>/experiments", methods=["GET", "POST"])
@valid_session_required
def project_experiments(project_id):
    from flask import request
    current, project, role, error = authorized_project(project_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(IncubationExperiment).filter_by(project_id=project.id).order_by(IncubationExperiment.created_at.desc()).all()
        return jsonify(experiments=[serialize_experiment(row) for row in rows])
    body, error = body_or_error()
    if error:
        return error
    title, issue = bounded_text(body.get("title"), "title", 180, required=True)
    hypothesis, issue_h = bounded_text(body.get("hypothesis"), "hypothesis", 4000, required=True)
    if issue or issue_h:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or issue_h}), 400
    experiment = IncubationExperiment(project_id=project.id, created_by_user_id=current.user_id, title=title, hypothesis=hypothesis,
                                      method=body.get("method"), success_criteria=body.get("success_criteria"), status="draft")
    db.session.add(experiment)
    log_activity(project.id, current.user_id, "experiment_created", {"title": title})
    db.session.commit()
    return jsonify(experiment=serialize_experiment(experiment)), 201


def serialize_experiment(row):
    return {"id": str(row.id), "title": row.title, "hypothesis": row.hypothesis, "method": row.method,
            "success_criteria": row.success_criteria, "status": row.status, "results": row.results,
            "started_at": row.started_at.isoformat() if row.started_at else None,
            "ended_at": row.ended_at.isoformat() if row.ended_at else None}


@incubator_blueprint.post("/incubator/experiments/<experiment_id>/results")
@valid_session_required
def record_experiment_results(experiment_id):
    from ...auth.session_service import get_current_session
    current = get_current_session()
    experiment_uuid = valid_uuid(experiment_id)
    experiment = db.session.get(IncubationExperiment, experiment_uuid) if experiment_uuid else None
    if not experiment:
        return jsonify(error={"code": "NOT_FOUND", "message": "Experiment not found"}), 404
    _, project, _, error = authorized_project(experiment.project_id, edit=True)
    if error:
        return error
    body, error = body_or_error()
    if error:
        return error
    action = body.get("action")
    if action not in {"start", "complete", "cancel"}:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Action must be start, complete, or cancel"}), 400
    now = datetime.now(timezone.utc)
    if action == "start":
        experiment.status = "active"
        experiment.started_at = experiment.started_at or now
    elif action == "cancel":
        experiment.status = "cancelled"
    else:
        results = body.get("results")
        if not isinstance(results, dict) or set(results) - {"observations", "interpretation", "next_actions", "success_criteria_met"}:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Results must separate observations, interpretation and next actions"}), 400
        for key in ("observations", "interpretation", "next_actions"):
            if key in results and (not isinstance(results[key], str) or len(results[key]) > 8000):
                return jsonify(error={"code": "VALIDATION_ERROR", "message": f"{key} must be text no longer than 8000 characters"}), 400
        if not results.get("observations", "").strip():
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Record actual observations before completing an experiment"}), 400
        experiment.results = results
        experiment.status = "completed"
        experiment.ended_at = now
    log_activity(project.id, current.user_id, f"experiment_{action}", {"experiment_id": str(experiment.id)})
    db.session.commit()
    return jsonify(experiment=serialize_experiment(experiment))


@incubator_blueprint.route("/incubator/projects/<project_id>/evidence", methods=["GET", "POST"])
@valid_session_required
def project_evidence(project_id):
    from flask import request
    current, project, role, error = authorized_project(project_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(IncubationEvidence).filter_by(project_id=project.id).order_by(IncubationEvidence.created_at.desc()).limit(200).all()
        return jsonify(evidence=[{"id": str(row.id), "title": row.title, "category": row.category,
                                 "classification": row.classification, "description": row.description,
                                 "source_url": row.source_url, "confidence": row.confidence,
                                 "created_at": row.created_at.isoformat()} for row in rows])
    body, error = body_or_error()
    if error:
        return error
    title, issue = bounded_text(body.get("title"), "title", 180, required=True)
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    categories = {"customer_feedback", "interview", "survey", "competitor", "market_research", "experiment", "document", "research"}
    classifications = {"verified_evidence", "user_reported", "ai_hypothesis", "unverified_assumption"}
    confidence = body.get("confidence", "medium")
    category = body.get("category", "research")
    classification = body.get("classification", "unverified_assumption")
    if category not in categories or classification not in classifications or confidence not in {"low", "medium", "high"}:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Evidence category, classification, or confidence is invalid"}), 400
    evidence = IncubationEvidence(project_id=project.id, created_by_user_id=current.user_id, title=title,
                                  category=category, classification=classification, description=body.get("description"),
                                  source_url=body.get("source_url"), confidence=confidence)
    db.session.add(evidence)
    log_activity(project.id, current.user_id, "evidence_added", {"classification": classification})
    db.session.commit()
    return jsonify(evidence={"id": str(evidence.id), "title": evidence.title, "classification": evidence.classification}), 201


@incubator_blueprint.route("/incubator/projects/<project_id>/risks", methods=["GET", "POST"])
@valid_session_required
def project_risks(project_id):
    from flask import request
    current, project, role, error = authorized_project(project_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(IncubationRisk).filter_by(project_id=project.id).order_by(IncubationRisk.created_at.desc()).all()
        return jsonify(risks=[serialize_risk(row) for row in rows])
    body, error = body_or_error()
    if error:
        return error
    title, issue = bounded_text(body.get("title"), "title", 180, required=True)
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    likelihood, impact = body.get("likelihood", 1), body.get("impact", 1)
    if not isinstance(likelihood, int) or not isinstance(impact, int) or not 1 <= likelihood <= 5 or not 1 <= impact <= 5:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Likelihood and impact must be integers from 1 to 5"}), 400
    risk = IncubationRisk(project_id=project.id, created_by_user_id=current.user_id, title=title,
                          category=body.get("category", "market"), description=body.get("description"),
                          likelihood=likelihood, impact=impact, mitigation=body.get("mitigation"))
    db.session.add(risk)
    db.session.commit()
    return jsonify(risk=serialize_risk(risk)), 201


def serialize_risk(row):
    return {"id": str(row.id), "title": row.title, "category": row.category,
            "description": row.description, "likelihood": row.likelihood, "impact": row.impact,
            "risk_score": row.likelihood * row.impact, "mitigation": row.mitigation, "status": row.status}


@incubator_blueprint.get("/incubator/projects/<project_id>/readiness")
@valid_session_required
def get_readiness(project_id):
    current, project, role, error = authorized_project(project_id)
    if error:
        return error
    completed = db.session.query(IncubationTask).filter_by(project_id=project.id, status="completed").count()
    total = db.session.query(IncubationTask).filter(IncubationTask.project_id == project.id, IncubationTask.status.notin_(["cancelled", "proposed"])).count()
    evidence_count = db.session.query(IncubationEvidence).filter_by(project_id=project.id).count()
    model = db.session.query(IncubationBusinessModel).filter_by(project_id=project.id).first()
    checks = [{"code": "idea", "label": "Business idea and problem defined", "complete": bool(project.idea_id)},
              {"code": "evidence", "label": "Validation evidence recorded", "complete": evidence_count > 0},
              {"code": "business_model", "label": "Nine-section business model canvas completed", "complete": bool(model and all(model.canvas.get(key) for key in CANVAS_KEYS))},
              {"code": "business_plan", "label": "Business plan saved", "complete": bool(db.session.query(IncubationDocument).filter_by(project_id=project.id, document_type="business_plan", archived_at=None).first())},
              {"code": "risks", "label": "At least one risk reviewed", "complete": db.session.query(IncubationRisk).filter_by(project_id=project.id).count() > 0},
              {"code": "tasks", "label": "Project tasks reviewed", "complete": total > 0 and completed == total}]
    return jsonify(assessment_type="internal_planning_checklist_not_legal_clearance", project_id=str(project.id),
                   checks=checks, completion_percent=round(sum(check["complete"] for check in checks) * 100 / len(checks)),
                   disclaimer="This internal checklist is not a guarantee of commercial success or legal authorization.")


@incubator_blueprint.post("/incubator/projects/<project_id>/readiness/assess")
@valid_session_required
def assess_readiness(project_id):
    current, project, role, error = authorized_project(project_id, edit=True)
    if error:
        return error
    # Persist a dated internal assessment document so the stage gate has a user-approved record.
    assessment = get_readiness_response(project.id)
    doc = IncubationDocument(project_id=project.id, created_by_user_id=current.user_id,
                             title="Internal launch readiness checklist", document_type="readiness_assessment",
                             content=assessment, is_ai_generated=False)
    db.session.add(doc)
    log_activity(project.id, current.user_id, "readiness_assessed", {"completion_percent": assessment["completion_percent"]})
    db.session.commit()
    return jsonify(assessment=assessment), 201


def get_readiness_response(project_id):
    model = db.session.query(IncubationBusinessModel).filter_by(project_id=project_id).first()
    evidence_count = db.session.query(IncubationEvidence).filter_by(project_id=project_id).count()
    project = db.session.get(IncubationProject, project_id)
    checks = [{"code": "idea", "complete": bool(project.idea_id)}, {"code": "evidence", "complete": evidence_count > 0},
              {"code": "business_model", "complete": bool(model and all(model.canvas.get(key) for key in CANVAS_KEYS))},
              {"code": "business_plan", "complete": bool(db.session.query(IncubationDocument).filter_by(project_id=project_id, document_type="business_plan", archived_at=None).first())},
              {"code": "risks", "complete": db.session.query(IncubationRisk).filter_by(project_id=project_id).count() > 0}]
    return {"assessment_type": "internal_planning_checklist_not_legal_clearance", "checks": checks,
            "completion_percent": round(sum(c["complete"] for c in checks) * 100 / len(checks)),
            "disclaimer": "This is an internal planning checklist, not legal clearance or a guarantee of success."}


@incubator_blueprint.route("/incubator/projects/<project_id>/documents", methods=["GET", "POST"])
@valid_session_required
def project_documents(project_id):
    from flask import request
    current, project, role, error = authorized_project(project_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(IncubationDocument).filter_by(project_id=project.id, archived_at=None).order_by(IncubationDocument.updated_at.desc()).all()
        return jsonify(documents=[serialize_document(row) for row in rows])
    body, error = body_or_error()
    if error:
        return error
    title, issue = bounded_text(body.get("title"), "title", 180, required=True)
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    content = body.get("content", {})
    if not isinstance(content, dict) or len(str(content)) > 30000:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Document content must be a JSON object no larger than 30KB"}), 400
    doc_type = body.get("document_type", "note")
    allowed = {"idea_brief", "business_plan", "mvp_plan", "research_report", "readiness_assessment", "incubation_report", "note"}
    if doc_type not in allowed:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Document type is invalid"}), 400
    doc = IncubationDocument(project_id=project.id, created_by_user_id=current.user_id, title=title,
                             document_type=doc_type, content=content, is_ai_generated=bool(body.get("is_ai_generated", False)))
    db.session.add(doc)
    db.session.flush()
    db.session.add(IncubationDocumentVersion(document_id=doc.id, version=1, content=content, changed_by_user_id=current.user_id))
    log_activity(project.id, current.user_id, "document_created", {"type": doc_type})
    db.session.commit()
    return jsonify(document=serialize_document(doc)), 201


def serialize_document(doc):
    return {"id": str(doc.id), "title": doc.title, "document_type": doc.document_type,
            "content": doc.content, "version": doc.version, "is_ai_generated": doc.is_ai_generated,
            "created_at": doc.created_at.isoformat(), "updated_at": doc.updated_at.isoformat()}


@incubator_blueprint.get("/incubator/documents/<document_id>")
@valid_session_required
def get_document(document_id):
    doc_uuid = valid_uuid(document_id)
    doc = db.session.get(IncubationDocument, doc_uuid) if doc_uuid else None
    if not doc:
        return jsonify(error={"code": "NOT_FOUND", "message": "Document not found"}), 404
    _, project, _, error = authorized_project(doc.project_id)
    if error:
        return error
    versions = db.session.query(IncubationDocumentVersion).filter_by(document_id=doc.id).order_by(IncubationDocumentVersion.version.desc()).limit(20).all()
    return jsonify(document=serialize_document(doc), versions=[{"version": row.version, "content": row.content, "created_at": row.created_at.isoformat()} for row in versions])


@incubator_blueprint.patch("/incubator/documents/<document_id>")
@valid_session_required
def update_document(document_id):
    current = get_current_session()
    doc_uuid = valid_uuid(document_id)
    doc = db.session.get(IncubationDocument, doc_uuid) if doc_uuid else None
    if not doc:
        return jsonify(error={"code": "NOT_FOUND", "message": "Document not found"}), 404
    _, project, _, error = authorized_project(doc.project_id, edit=True)
    if error:
        return error
    body, error = body_or_error()
    if error:
        return error
    content = body.get("content")
    if not isinstance(content, dict) or len(str(content)) > 30000:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Document content must be a JSON object no larger than 30KB"}), 400
    doc.version += 1
    doc.content = content
    if "title" in body:
        title, issue = bounded_text(body["title"], "title", 180, required=True)
        if issue:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
        doc.title = title
    db.session.add(IncubationDocumentVersion(document_id=doc.id, version=doc.version, content=content, changed_by_user_id=current.user_id))
    db.session.commit()
    return jsonify(document=serialize_document(doc))


@incubator_blueprint.get("/incubator/projects/<project_id>/analytics")
@valid_session_required
def project_analytics(project_id):
    current, project, role, error = authorized_project(project_id)
    if error:
        return error
    task_total = db.session.query(IncubationTask).filter(IncubationTask.project_id == project.id, IncubationTask.status.notin_(["cancelled", "proposed"])).count()
    task_done = db.session.query(IncubationTask).filter_by(project_id=project.id, status="completed").count()
    experiments = db.session.query(IncubationExperiment).filter_by(project_id=project.id).count()
    evidence = db.session.query(IncubationEvidence).filter_by(project_id=project.id).count()
    return jsonify(project_id=str(project.id), current_stage=project.current_stage,
                   metrics={"total_tasks": task_total, "completed_tasks": task_done,
                            "validation_experiments": experiments, "evidence_items": evidence,
                            "business_model_completion_percent": _canvas_percent(project.id)},
                   note="These are project activity metrics, not market validation, traction, revenue, or profitability.")


def _canvas_percent(project_id):
    model = db.session.query(IncubationBusinessModel).filter_by(project_id=project_id).first()
    if not model:
        return 0
    return round(sum(bool(model.canvas.get(key)) for key in CANVAS_KEYS) * 100 / len(CANVAS_KEYS))


@incubator_blueprint.get("/incubator/analytics/me")
@valid_session_required
def portfolio_analytics():
    from ...auth.session_service import get_current_session
    from ..models import IncubationIdea
    current = get_current_session()
    projects = db.session.query(IncubationProject).filter_by(owner_user_id=current.user_id).all()
    return jsonify(ideas=db.session.query(IncubationIdea).filter_by(owner_user_id=current.user_id).count(),
                   projects=len(projects), stages={stage: sum(project.current_stage == stage for project in projects) for stage in PROJECT_STAGES},
                   archived_projects=sum(project.status == "archived" for project in projects))


@incubator_blueprint.get("/incubator/projects/<project_id>/market-research")
@valid_session_required
def get_market_research(project_id):
    current, project, role, error = authorized_project(project_id)
    if error:
        return error
    rows = db.session.query(IncubationEvidence).filter_by(project_id=project.id, category="market_research").order_by(IncubationEvidence.created_at.desc()).all()
    return jsonify(research=[{"id": str(row.id), "title": row.title, "classification": row.classification,
                             "description": row.description, "source_url": row.source_url,
                             "created_at": row.created_at.isoformat()} for row in rows],
                   notice="No live web research is performed. Add sourced research manually; estimates and hypotheses must be labelled.")


@incubator_blueprint.post("/incubator/projects/<project_id>/market-research")
@valid_session_required
def add_market_research(project_id):
    current, project, role, error = authorized_project(project_id, edit=True)
    if error:
        return error
    body, error = body_or_error()
    if error:
        return error
    title, issue = bounded_text(body.get("title"), "title", 180, required=True)
    classification = body.get("classification", "unverified_assumption")
    confidence = body.get("confidence", "medium")
    if issue or classification not in {"verified_evidence", "user_reported", "ai_hypothesis", "unverified_assumption"} or confidence not in {"low", "medium", "high"}:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or "Research classification or confidence is invalid"}), 400
    row = IncubationEvidence(project_id=project.id, created_by_user_id=current.user_id, title=title,
                             category="market_research", classification=classification,
                             description=body.get("description"), source_url=body.get("source_url"), confidence=confidence)
    db.session.add(row)
    db.session.commit()
    return jsonify(research={"id": str(row.id), "title": row.title, "classification": row.classification}), 201


@incubator_blueprint.route("/incubator/projects/<project_id>/competitors", methods=["GET", "POST"])
@valid_session_required
def competitors(project_id):
    from flask import request
    current, project, role, error = authorized_project(project_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(IncubationEvidence).filter_by(project_id=project.id, category="competitor").order_by(IncubationEvidence.created_at.desc()).all()
        return jsonify(competitors=[{"id": str(row.id), "name": row.title, "description": row.description,
                                     "source_url": row.source_url, "classification": row.classification,
                                     "researched_at": row.created_at.isoformat()} for row in rows],
                       notice="Competitor data is manual research; no competitors or prices are invented.")
    body, error = body_or_error()
    if error:
        return error
    name, issue = bounded_text(body.get("name"), "name", 180, required=True)
    if issue:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue}), 400
    row = IncubationEvidence(project_id=project.id, created_by_user_id=current.user_id, title=name,
                             category="competitor", classification="user_reported",
                             description=body.get("description"), source_url=body.get("website"), confidence="medium")
    db.session.add(row)
    db.session.commit()
    return jsonify(competitor={"id": str(row.id), "name": row.title, "classification": row.classification}), 201


@incubator_blueprint.route("/incubator/projects/<project_id>/discovery", methods=["GET", "POST"])
@valid_session_required
def discovery(project_id):
    from flask import request
    current, project, role, error = authorized_project(project_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(IncubationEvidence).filter(IncubationEvidence.project_id == project.id,
                        IncubationEvidence.category.in_(["customer_feedback", "interview", "survey"])).order_by(IncubationEvidence.created_at.desc()).all()
        return jsonify(discovery_records=[{"id": str(row.id), "title": row.title, "category": row.category,
                                           "classification": row.classification, "description": row.description,
                                           "created_at": row.created_at.isoformat()} for row in rows],
                       consent_reminder="Get participant consent and avoid collecting unnecessary personal information.")
    body, error = body_or_error()
    if error:
        return error
    category = body.get("category", "customer_feedback")
    if category not in {"customer_feedback", "interview", "survey"}:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Discovery category must be interview, survey, or customer_feedback"}), 400
    title, issue = bounded_text(body.get("title"), "title", 180, required=True)
    description, issue_desc = bounded_text(body.get("description"), "description", 8000)
    if issue or issue_desc:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or issue_desc}), 400
    row = IncubationEvidence(project_id=project.id, created_by_user_id=current.user_id, title=title,
                             category=category, classification=body.get("classification", "user_reported"),
                             description=description, confidence=body.get("confidence", "medium"))
    if row.classification not in {"verified_evidence", "user_reported", "ai_hypothesis", "unverified_assumption"} or row.confidence not in {"low", "medium", "high"}:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Evidence classification or confidence is invalid"}), 400
    db.session.add(row)
    log_activity(project.id, current.user_id, "discovery_record_added", {"category": category})
    db.session.commit()
    return jsonify(discovery_record={"id": str(row.id), "category": row.category, "classification": row.classification}), 201


@incubator_blueprint.get("/incubator/projects/<project_id>/business-plan")
@valid_session_required
def get_business_plan(project_id):
    current, project, role, error = authorized_project(project_id)
    if error:
        return error
    doc = db.session.query(IncubationDocument).filter_by(project_id=project.id, document_type="business_plan", archived_at=None).order_by(IncubationDocument.updated_at.desc()).first()
    return jsonify(business_plan=serialize_document(doc) if doc else None,
                   sections=["Executive summary", "Business overview", "Problem and solution", "Market research", "Customers", "Competitors", "Value proposition", "Business model", "Marketing and sales", "Operations", "Team", "Legal considerations to investigate", "Risks", "Startup resources", "Financial assumptions and scenarios", "Milestones", "Sources and limitations"],
                   disclaimer="Projections are scenarios, not guaranteed results or professional financial or legal advice.")


@incubator_blueprint.post("/incubator/projects/<project_id>/business-plan/generate")
@valid_session_required
def generate_business_plan(project_id):
    current, project, role, error = authorized_project(project_id)
    if error:
        return error
    from .ai_routes import _call_ai, _load_prompt
    import json
    idea = db.session.get(IncubationIdea, project.idea_id) if project.idea_id else None
    model = db.session.query(IncubationBusinessModel).filter_by(project_id=project.id).first()
    evidence = db.session.query(IncubationEvidence).filter_by(project_id=project.id).limit(25).all()
    context = {"project": {"title": project.title, "industry": project.industry, "target_location": project.target_location,
                            "stage": project.current_stage},
               "idea": {"problem": idea.problem, "solution": idea.proposed_solution,
                        "customers": idea.intended_customers, "revenue_hypothesis": idea.revenue_hypothesis} if idea else None,
               "business_model": model.canvas if model else None,
               "evidence": [{"title": row.title, "classification": row.classification, "description": row.description} for row in evidence]}
    prompt = "Return only a JSON object with sections (object), assumptions (array), missing_information (array), and limitations (array). Do not invent facts, market statistics, customer commitments, financial statements or legal approvals. Label estimates and hypotheses. Project data: " + json.dumps(context, ensure_ascii=False)[:12000]
    try:
        response = _call_ai(prompt, _load_prompt("mentor_v1.md") + " Generate an editable business-plan draft; do not save or replace founder content.")
        draft = json.loads(response.text)
        if not isinstance(draft, dict) or not all(isinstance(draft.get(key), expected) for key, expected in (("sections", dict), ("assumptions", list), ("missing_information", list), ("limitations", list))):
            raise ValueError("Invalid business plan structure")
        if len(json.dumps(draft, ensure_ascii=False)) > 30000:
            raise ValueError("Business plan is too large")
    except Exception:
        return jsonify(error={"code": "AI_RESPONSE_INVALID", "message": "No plan was saved. The configured AI provider is unavailable or returned invalid structured content."}), 502
    return jsonify(draft=draft, generated_by_ai=True, saved=False, provider=response.provider,
                   notice="Review and explicitly save this AI-generated draft; generated values are not verified."), 200


@incubator_blueprint.patch("/incubator/projects/<project_id>/business-plan")
@valid_session_required
def save_business_plan(project_id):
    current, project, role, error = authorized_project(project_id, edit=True)
    if error:
        return error
    body, error = body_or_error()
    if error:
        return error
    title, issue = bounded_text(body.get("title", "Business plan draft"), "title", 180, required=True)
    content = body.get("content")
    if issue or not isinstance(content, dict) or len(str(content)) > 30000:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or "Business plan content must be a JSON object no larger than 30KB"}), 400
    doc = db.session.query(IncubationDocument).filter_by(project_id=project.id, document_type="business_plan", archived_at=None).order_by(IncubationDocument.updated_at.desc()).first()
    if not doc:
        doc = IncubationDocument(project_id=project.id, created_by_user_id=current.user_id, title=title, document_type="business_plan", content=content)
        db.session.add(doc)
        db.session.flush()
        db.session.add(IncubationDocumentVersion(document_id=doc.id, version=1, content=content, changed_by_user_id=current.user_id))
    else:
        doc.version += 1
        doc.title = title
        doc.content = content
        db.session.add(IncubationDocumentVersion(document_id=doc.id, version=doc.version, content=content, changed_by_user_id=current.user_id))
    db.session.commit()
    return jsonify(business_plan=serialize_document(doc))


@incubator_blueprint.get("/incubator/projects/<project_id>/mvp")
@valid_session_required
def get_mvp(project_id):
    current, project, role, error = authorized_project(project_id)
    if error:
        return error
    doc = db.session.query(IncubationDocument).filter_by(project_id=project.id, document_type="mvp_plan", archived_at=None).order_by(IncubationDocument.updated_at.desc()).first()
    return jsonify(mvp_plan=serialize_document(doc) if doc else None,
                   checklist=["Target user", "Core problem", "Essential features", "Excluded features", "User stories and acceptance criteria", "Prototype requirements", "Testing and feedback plan"])


@incubator_blueprint.put("/incubator/projects/<project_id>/mvp")
@valid_session_required
def save_mvp(project_id):
    current, project, role, error = authorized_project(project_id, edit=True)
    if error:
        return error
    body, error = body_or_error()
    if error:
        return error
    content = body.get("content")
    if not isinstance(content, dict) or len(str(content)) > 30000:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "MVP plan must be a JSON object no larger than 30KB"}), 400
    doc = db.session.query(IncubationDocument).filter_by(project_id=project.id, document_type="mvp_plan", archived_at=None).first()
    if not doc:
        doc = IncubationDocument(project_id=project.id, created_by_user_id=current.user_id, title="MVP plan", document_type="mvp_plan", content=content)
        db.session.add(doc)
        db.session.flush()
        db.session.add(IncubationDocumentVersion(document_id=doc.id, version=1, content=content, changed_by_user_id=current.user_id))
    else:
        doc.version += 1
        doc.content = content
        db.session.add(IncubationDocumentVersion(document_id=doc.id, version=doc.version, content=content, changed_by_user_id=current.user_id))
    db.session.commit()
    return jsonify(mvp_plan=serialize_document(doc))


@incubator_blueprint.route("/incubator/projects/<project_id>/startup-costs", methods=["GET", "POST"])
@valid_session_required
def startup_costs(project_id):
    from flask import request
    current, project, role, error = authorized_project(project_id, edit=request.method == "POST")
    if error:
        return error
    if request.method == "POST":
        body, error = body_or_error()
        if error:
            return error
        title, issue = bounded_text(body.get("title"), "title", 180, required=True)
        try:
            amount = Decimal(str(body.get("amount", "")))
            if not amount.is_finite() or amount < 0 or amount > Decimal("999999999999.99"):
                raise InvalidOperation
            amount = amount.quantize(Decimal("0.01"))
        except (InvalidOperation, ValueError):
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Amount must be a non-negative decimal within the supported range"}), 400
        currency = body.get("currency", "KES")
        cadence = body.get("cadence", "one_time")
        if issue or not isinstance(currency, str) or len(currency) != 3 or not currency.isalpha() or cadence not in {"one_time", "monthly", "annual"}:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": issue or "Currency or cost cadence is invalid"}), 400
        optional = body.get("optional", False)
        if not isinstance(optional, bool):
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "optional must be a boolean"}), 400
        row = IncubationStartupCost(project_id=project.id, created_by_user_id=current.user_id, title=title,
                                    category=body.get("category", "other"), amount=amount, currency=currency.upper(),
                                    cadence=cadence, optional=optional, source_note=body.get("source_note"))
        db.session.add(row)
        log_activity(project.id, current.user_id, "startup_cost_added", {"currency": currency.upper()})
        db.session.commit()
        return jsonify(cost={"id": str(row.id), "title": row.title, "amount": str(row.amount), "currency": row.currency}), 201
    rows = db.session.query(IncubationStartupCost).filter_by(project_id=project.id).order_by(IncubationStartupCost.created_at.desc()).all()
    grouped = {}
    for row in rows:
        bucket = grouped.setdefault(row.currency, {"one_time_required": Decimal("0"), "one_time_optional": Decimal("0"), "monthly_required": Decimal("0"), "annual_required": Decimal("0")})
        key = ("one_time_" + ("optional" if row.optional else "required")) if row.cadence == "one_time" else (row.cadence + "_required")
        if not row.optional or row.cadence == "one_time":
            bucket[key] += Decimal(row.amount)
    totals = {currency: {key: str(value.quantize(Decimal("0.01"))) for key, value in sums.items()} for currency, sums in grouped.items()}
    return jsonify(costs=[{"id": str(row.id), "title": row.title, "category": row.category,
                          "amount": str(row.amount), "currency": row.currency, "cadence": row.cadence,
                          "optional": row.optional, "source_note": row.source_note} for row in rows],
                   totals=totals, disclaimer="Estimates are editable scenarios, not financial advice or guaranteed results.")


@incubator_blueprint.route("/incubator/projects/<project_id>/revenue-model", methods=["GET", "PUT"])
@valid_session_required
def revenue_model(project_id):
    from flask import request
    current, project, role, error = authorized_project(project_id, edit=request.method == "PUT")
    if error:
        return error
    scenario = db.session.query(IncubationRevenueScenario).filter_by(project_id=project.id).first()
    if request.method == "PUT":
        body, error = body_or_error()
        if error:
            return error
        try:
            values = {key: Decimal(str(body.get(key, ""))).quantize(Decimal("0.01")) for key in ("unit_price", "variable_cost_per_unit", "monthly_fixed_cost")}
            if any(not value.is_finite() or value < 0 or value > Decimal("999999999999.99") for value in values.values()):
                raise InvalidOperation
        except (InvalidOperation, ValueError):
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Revenue and cost assumptions must be finite non-negative decimals"}), 400
        currency = body.get("currency", "KES")
        assumptions = body.get("assumptions", {})
        if not isinstance(currency, str) or len(currency) != 3 or not currency.isalpha() or not isinstance(assumptions, dict) or len(str(assumptions)) > 5000:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Currency or assumptions are invalid"}), 400
        if not scenario:
            scenario = IncubationRevenueScenario(project_id=project.id, created_by_user_id=current.user_id, currency=currency.upper(), **values, assumptions=assumptions)
            db.session.add(scenario)
        else:
            scenario.version += 1
            scenario.currency = currency.upper()
            for key, value in values.items():
                setattr(scenario, key, value)
            scenario.assumptions = assumptions
        db.session.commit()
    if not scenario:
        return jsonify(scenario=None, disclaimer="Projections are scenarios, not forecasts or financial advice.")
    contribution = Decimal(scenario.unit_price) - Decimal(scenario.variable_cost_per_unit)
    break_even = ceil(Decimal(scenario.monthly_fixed_cost) / contribution) if contribution > 0 else None
    margin_percent = (contribution / Decimal(scenario.unit_price) * 100) if Decimal(scenario.unit_price) > 0 else None
    return jsonify(scenario={"currency": scenario.currency, "unit_price": str(scenario.unit_price),
                             "variable_cost_per_unit": str(scenario.variable_cost_per_unit),
                             "monthly_fixed_cost": str(scenario.monthly_fixed_cost), "assumptions": scenario.assumptions,
                             "version": scenario.version,
                             "contribution_per_unit": str(contribution.quantize(Decimal("0.01"))),
                             "contribution_margin_percent": str(margin_percent.quantize(Decimal("0.01"))) if margin_percent is not None else None,
                             "break_even_units_per_month": break_even},
                   disclaimer="Scenario calculations use founder-entered assumptions; they are not forecasts, guarantees or financial advice.")
