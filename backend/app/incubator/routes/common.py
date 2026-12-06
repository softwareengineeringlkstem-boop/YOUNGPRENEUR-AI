"""Shared request validation and serialization for Incubator routes."""

import uuid
from flask import jsonify, request
from ..models import IncubationActivity, IncubationIdea, IncubationProject
from ..policies import project_or_error

IDEA_FIELDS = {
    "title": 180, "short_description": 500, "detailed_description": 12000,
    "problem": 8000, "proposed_solution": 8000, "intended_customers": 4000,
    "target_location": 180, "industry": 100, "category": 100,
    "product_service": 4000, "why_it_matters": 4000, "alternatives": 4000,
    "differentiation": 4000, "revenue_hypothesis": 4000, "founder_experience": 4000,
}
PROJECT_STAGES = ["idea_discovery", "initial_screening", "customer_discovery", "market_research",
                  "business_model", "business_planning", "mvp_planning", "validation",
                  "launch_preparation", "incubation_completion"]
TASK_STATUSES = {"not_started", "in_progress", "waiting", "under_review", "completed", "cancelled", "proposed"}


def body_or_error():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return None, (jsonify(error={"code": "VALIDATION_ERROR", "message": "A JSON object is required"}), 400)
    if len(request.get_data(cache=True)) > 65536:
        return None, (jsonify(error={"code": "PAYLOAD_TOO_LARGE", "message": "Request body is too large"}), 413)
    return body, None


def valid_uuid(value):
    try:
        return uuid.UUID(str(value))
    except (TypeError, ValueError):
        return None


def bounded_text(value, field, max_length, required=False):
    if value is None:
        return None, None
    if not isinstance(value, str):
        return None, f"{field} must be text"
    value = value.strip()
    if required and not value:
        return None, f"{field} is required"
    if len(value) > max_length:
        return None, f"{field} must be at most {max_length} characters"
    return value, None


def serialize_idea(idea):
    return {"id": str(idea.id), "title": idea.title, "short_description": idea.short_description,
            "detailed_description": idea.detailed_description, "problem": idea.problem,
            "proposed_solution": idea.proposed_solution, "intended_customers": idea.intended_customers,
            "target_location": idea.target_location, "industry": idea.industry, "category": idea.category,
            "product_service": idea.product_service, "why_it_matters": idea.why_it_matters,
            "alternatives": idea.alternatives, "differentiation": idea.differentiation,
            "revenue_hypothesis": idea.revenue_hypothesis, "assumptions": idea.assumptions or [],
            "risks": idea.risks or [], "startup_resources": idea.startup_resources or [],
            "founder_experience": idea.founder_experience, "objectives": idea.objectives or [],
            "status": idea.status, "created_at": idea.created_at.isoformat(), "updated_at": idea.updated_at.isoformat()}


def serialize_project(project, role=None):
    return {"id": str(project.id), "idea_id": str(project.idea_id) if project.idea_id else None,
            "title": project.title, "description": project.description, "industry": project.industry,
            "target_location": project.target_location, "current_stage": project.current_stage,
            "status": project.status, "visibility": project.visibility, "role": role,
            "created_at": project.created_at.isoformat(), "updated_at": project.updated_at.isoformat()}


def log_activity(project_id, actor_id, action, details=None):
    from ...extensions import db
    db.session.add(IncubationActivity(project_id=project_id, actor_user_id=actor_id, action=action, details=details or {}))


def authorized_project(project_id, edit=False):
    return project_or_error(project_id, edit=edit)
