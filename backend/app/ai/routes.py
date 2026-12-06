"""AI Mentor, conversation, preference, feedback and usage APIs."""

import uuid
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from ..auth.decorators import login_required
from ..auth.session_service import get_current_session
from ..extensions import db
from .gateway.ai_gateway import AIGateway
from .gateway.provider_registry import ProviderRegistry
from .conversations.models import AIConversation, AIMessage, AIPreference, AIUsageRecord
from .conversations.feedback import AIFeedback
from .mentor.system_prompts import LEARNING_MODES, MENTOR_SYSTEM_PROMPT
from .orchestrator.orchestrator import AIOrchestrator
from .safety.input_output import sanitize_renderable_text, validate_user_prompt
from .usage.tracker import estimate_usage_cost


ai_blueprint = Blueprint("ai", __name__)
gateway = AIGateway(ProviderRegistry())
orchestrator = AIOrchestrator(gateway)


@ai_blueprint.get("/ai/mentor/status")
@login_required
def mentor_status():
    return jsonify(status="available", provider="mock", live_provider={"openai": False, "xai": False},
                   notice="Mock mentor response mode is active. Configure verified provider keys for live generation.")


@ai_blueprint.get("/ai/mentor/modes")
@login_required
def mentor_modes():
    return jsonify(modes=[{"code": code, "description": description} for code, description in LEARNING_MODES.items()])


@ai_blueprint.get("/ai/mentor/suggestions")
@login_required
def mentor_suggestions():
    return jsonify(suggestions=[
        "Help me discover a business idea.",
        "Explain how profit differs from revenue.",
        "Help me understand my target customers.",
        "Teach me how to create a business model.",
        "Explain how to price a product.",
        "Help me prepare a responsible business plan.",
    ])


@ai_blueprint.get("/ai/conversations")
@login_required
def list_conversations():
    current = get_current_session()
    rows = db.session.query(AIConversation).filter_by(user_id=current.user_id).filter(AIConversation.status != "deleted").order_by(AIConversation.updated_at.desc()).all()
    return jsonify(conversations=[{"id": str(row.id), "title": row.title, "learning_mode": row.learning_mode,
                                  "created_at": row.created_at.isoformat(), "updated_at": row.updated_at.isoformat()} for row in rows])


@ai_blueprint.post("/ai/conversations")
@login_required
def create_conversation():
    current = get_current_session()
    data = request.get_json(silent=True) or {}
    learning_mode = str(data.get("learning_mode", "beginner"))
    if learning_mode not in LEARNING_MODES:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Learning mode is not recognized"}), 400
    title = str(data.get("title", "New conversation") or "New conversation")[:180]
    row = AIConversation(user_id=current.user_id, title=title, learning_mode=learning_mode,
                         organization_id=data.get("organization_id"), business_id=data.get("business_id"),
                         selected_provider="mock")
    db.session.add(row)
    db.session.commit()
    return jsonify(conversation={"id": str(row.id), "title": row.title, "learning_mode": row.learning_mode}), 201


@ai_blueprint.get("/ai/conversations/<conversation_id>")
@login_required
def get_conversation(conversation_id):
    current = get_current_session()
    try:
        cid = uuid.UUID(conversation_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Conversation not found"}), 404
    conversation = db.session.query(AIConversation).filter_by(id=cid, user_id=current.user_id).first()
    if not conversation:
        return jsonify(error={"code": "NOT_FOUND", "message": "Conversation not found"}), 404
    messages = db.session.query(AIMessage).filter_by(conversation_id=conversation.id).order_by(AIMessage.created_at.asc()).all()
    return jsonify(conversation={"id": str(conversation.id), "title": conversation.title,
                                 "learning_mode": conversation.learning_mode,
                                 "messages": [{"id": str(row.id), "role": row.role,
                                               "content": row.content, "status": row.status,
                                               "provider": row.provider, "model": row.model,
                                               "created_at": row.created_at.isoformat()} for row in messages]})


@ai_blueprint.patch("/ai/conversations/<conversation_id>")
@login_required
def update_conversation(conversation_id):
    current = get_current_session()
    try:
        cid = uuid.UUID(conversation_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Conversation not found"}), 404
    conversation = db.session.query(AIConversation).filter_by(id=cid, user_id=current.user_id).first()
    if not conversation:
        return jsonify(error={"code": "NOT_FOUND", "message": "Conversation not found"}), 404
    data = request.get_json(silent=True) or {}
    if "title" in data:
        conversation.title = str(data["title"] or "Untitled conversation")[:180]
    if "learning_mode" in data:
        if data["learning_mode"] not in LEARNING_MODES:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Learning mode is not recognized"}), 400
        conversation.learning_mode = data["learning_mode"]
    db.session.commit()
    return jsonify(status="ok", conversation={"id": str(conversation.id), "title": conversation.title,
                                               "learning_mode": conversation.learning_mode})


@ai_blueprint.delete("/ai/conversations/<conversation_id>")
@login_required
def delete_conversation(conversation_id):
    current = get_current_session()
    try:
        cid = uuid.UUID(conversation_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Conversation not found"}), 404
    conversation = db.session.query(AIConversation).filter_by(id=cid, user_id=current.user_id).first()
    if not conversation:
        return jsonify(error={"code": "NOT_FOUND", "message": "Conversation not found"}), 404
    conversation.status = "deleted"
    conversation.archived_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify(status="ok")


@ai_blueprint.post("/ai/conversations/<conversation_id>/messages")
@login_required
def send_message(conversation_id):
    current = get_current_session()
    try:
        cid = uuid.UUID(conversation_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Conversation not found"}), 404
    conversation = db.session.query(AIConversation).filter_by(id=cid, user_id=current.user_id).first()
    if not conversation:
        return jsonify(error={"code": "NOT_FOUND", "message": "Conversation not found"}), 404
    data = request.get_json(silent=True) or {}
    try:
        prompt = validate_user_prompt(data.get("prompt", ""))
    except ValueError as error:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": str(error)}), 400

    history_rows = db.session.query(AIMessage).filter_by(conversation_id=conversation.id).order_by(AIMessage.created_at.asc()).limit(20).all()
    history = tuple({"role": row.role, "content": row.content} for row in history_rows)
    mode_instruction = LEARNING_MODES.get(conversation.learning_mode, LEARNING_MODES["beginner"])
    system_prompt = f"{MENTOR_SYSTEM_PROMPT}\nLearning mode: {mode_instruction}"

    try:
        response = orchestrator.generate("mock", "mock-model", prompt, system_prompt, history)
    except Exception as error:
        return jsonify(error={"code": "AI_PROVIDER_UNAVAILABLE", "message": str(error)}), 503

    user_message = AIMessage(conversation_id=conversation.id, role="user", content=prompt, status="completed")
    db.session.add(user_message)
    db.session.flush()
    assistant_content = sanitize_renderable_text(response.text)
    assistant_message = AIMessage(conversation_id=conversation.id, role="assistant", content=assistant_content,
                                  status="completed", provider=response.provider, model=response.model,
                                  input_tokens=response.usage.get("input_tokens", 0),
                                  output_tokens=response.usage.get("output_tokens", 0),
                                  total_tokens=response.usage.get("total_tokens", 0))
    db.session.add(assistant_message)
    db.session.flush()
    usage = AIUsageRecord(user_id=current.user_id, organization_id=conversation.organization_id,
                          business_id=conversation.business_id, conversation_id=conversation.id,
                          message_id=assistant_message.id, provider=response.provider, model=response.model,
                          input_tokens=assistant_message.input_tokens or 0,
                          output_tokens=assistant_message.output_tokens or 0,
                          estimated_cost=estimate_usage_cost(assistant_message.input_tokens or 0,
                                                             assistant_message.output_tokens or 0),
                          request_status="completed")
    db.session.add(usage)
    db.session.commit()
    return jsonify(message={"id": str(assistant_message.id), "role": "assistant", "content": assistant_content,
                            "provider": response.provider, "model": response.model,
                            "usage": response.usage})


@ai_blueprint.post("/ai/feedback")
@login_required
def feedback():
    current = get_current_session()
    data = request.get_json(silent=True) or {}
    try:
        conversation_id = uuid.UUID(str(data.get("conversation_id", "")))
        message_id = uuid.UUID(str(data.get("message_id", "")))
    except (TypeError, ValueError):
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Conversation and message IDs are required"}), 400
    conversation = db.session.query(AIConversation).filter_by(id=conversation_id, user_id=current.user_id).first()
    message = db.session.query(AIMessage).filter_by(id=message_id, conversation_id=conversation_id).first()
    if not conversation or not message:
        return jsonify(error={"code": "NOT_FOUND", "message": "Conversation or message not found"}), 404
    feedback_type = str(data.get("feedback_type", ""))
    if feedback_type not in {"helpful", "unhelpful", "inaccurate", "unsafe"}:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Feedback type is not recognized"}), 400
    row = AIFeedback(user_id=current.user_id, conversation_id=conversation.id, message_id=message.id,
                     feedback_type=feedback_type, comment=str(data.get("comment", "") or "")[:2000])
    db.session.add(row)
    db.session.commit()
    return jsonify(status="ok", feedback_id=str(row.id))


@ai_blueprint.get("/ai/preferences")
@login_required
def get_preferences():
    current = get_current_session()
    preference = db.session.query(AIPreference).filter_by(user_id=current.user_id).first()
    if not preference:
        return jsonify(preferences={"preferred_provider": "mock", "preferred_model": None,
                                   "learning_mode": "beginner", "response_style": "balanced",
                                   "preferred_language": "en", "personalization_enabled": True})
    return jsonify(preferences={"preferred_provider": preference.preferred_provider,
                               "preferred_model": preference.preferred_model,
                               "learning_mode": preference.learning_mode,
                               "response_style": preference.response_style,
                               "preferred_language": preference.preferred_language,
                               "personalization_enabled": preference.personalization_enabled})


@ai_blueprint.patch("/ai/preferences")
@login_required
def update_preferences():
    current = get_current_session()
    preference = db.session.query(AIPreference).filter_by(user_id=current.user_id).first()
    if not preference:
        preference = AIPreference(user_id=current.user_id)
        db.session.add(preference)
    data = request.get_json(silent=True) or {}
    if "learning_mode" in data:
        if data["learning_mode"] not in LEARNING_MODES:
            return jsonify(error={"code": "VALIDATION_ERROR", "message": "Learning mode is not recognized"}), 400
        preference.learning_mode = data["learning_mode"]
    if "preferred_provider" in data:
        preference.preferred_provider = str(data["preferred_provider"])[:32]
    if "preferred_model" in data:
        preference.preferred_model = str(data["preferred_model"])[:128] if data["preferred_model"] else None
    if "response_style" in data:
        preference.response_style = str(data["response_style"])[:32]
    if "preferred_language" in data:
        preference.preferred_language = str(data["preferred_language"])[:16]
    if "personalization_enabled" in data:
        preference.personalization_enabled = bool(data["personalization_enabled"])
    db.session.commit()
    return jsonify(status="ok")


@ai_blueprint.get("/ai/usage")
@login_required
def usage():
    current = get_current_session()
    rows = db.session.query(AIUsageRecord).filter_by(user_id=current.user_id).order_by(AIUsageRecord.created_at.desc()).limit(100).all()
    return jsonify(usage={"request_count": len(rows),
                          "input_tokens": sum(row.input_tokens for row in rows),
                          "output_tokens": sum(row.output_tokens for row in rows),
                          "estimated_cost": str(sum((row.estimated_cost for row in rows), 0)),
                          "currency": "USD", "records": [{"id": str(row.id), "provider": row.provider,
                                                           "model": row.model, "status": row.request_status,
                                                           "created_at": row.created_at.isoformat()} for row in rows]})
