"""Authenticated user profile and preferences APIs."""

from flask import Blueprint, jsonify, request, session

from ..auth.decorators import login_required
from ..auth.session_service import get_current_session
from ..extensions import db
from ..models import AccountDeletionRequest, AuditLog, User, UserPreferences, UserProfile


users_blueprint = Blueprint("users", __name__)


@users_blueprint.get("/users/me")
@login_required
def get_profile():
    current = get_current_session()
    if not current:
        session.clear()
        return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401
    user = db.session.get(User, current.user_id)
    profile = db.session.query(UserProfile).filter_by(user_id=user.id).first()
    preferences = db.session.query(UserPreferences).filter_by(user_id=user.id).first()
    return jsonify(user={
        "id": str(user.id),
        "email": user.email,
        "email_verified": user.email_verified_at is not None,
        "account_status": user.account_status,
        "profile": {
            "first_name": profile.first_name if profile else None,
            "middle_name": profile.middle_name if profile else None,
            "last_name": profile.last_name if profile else None,
            "display_name": profile.display_name if profile else None,
            "bio": profile.bio if profile else None,
            "country_code": profile.country_code if profile else None,
            "region": profile.region if profile else None,
            "city": profile.city if profile else None,
            "timezone": profile.timezone if profile else None,
            "preferred_language": profile.preferred_language if profile else None,
            "entrepreneur_category": profile.entrepreneur_category if profile else None,
            "experience_level": profile.experience_level if profile else None,
            "entrepreneurship_stage": profile.entrepreneurship_stage if profile else None,
        } if profile else None,
        "preferences": {
            "theme": preferences.theme if preferences else "dark",
            "language": preferences.language if preferences else "en",
            "timezone": preferences.timezone if preferences else None,
            "notification_preferences": preferences.notification_preferences if preferences else {},
            "accessibility_preferences": preferences.accessibility_preferences if preferences else {},
            "dashboard_preferences": preferences.dashboard_preferences if preferences else {},
        } if preferences else {"theme": "dark", "language": "en"},
    })


@users_blueprint.patch("/users/me")
@login_required
def update_profile():
    current = get_current_session()
    if not current:
        return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401
    profile = db.session.query(UserProfile).filter_by(user_id=current.user_id).first()
    if not profile:
        return jsonify(error={"code": "NOT_FOUND", "message": "Profile not found"}), 404

    data = request.get_json(silent=True) or {}
    protected = {"id", "user_id", "account_status", "email_verified_at", "role", "roles", "guardian_status"}
    if protected.intersection(data):
        return jsonify(error={"code": "PROTECTED_FIELD", "message": "Protected fields cannot be updated"}), 400

    allowed = {"first_name", "middle_name", "last_name", "display_name", "bio", "country_code", "region", "city", "timezone", "preferred_language", "entrepreneur_category", "experience_level", "entrepreneurship_stage"}
    fields = {key: value for key, value in data.items() if key in allowed}
    if not isinstance(fields.get("display_name", "valid"), str) or len(fields.get("display_name", "valid")) > 120:
        return jsonify(error={"code": "VALIDATION_ERROR", "message": "Invalid display name"}), 400

    for key, value in fields.items():
        setattr(profile, key, value)
    db.session.add(AuditLog(actor_user_id=current.user_id, target_user_id=current.user_id,
                            event_type="profile.updated", outcome="success", safe_metadata={"fields": list(fields)}))
    db.session.commit()
    return jsonify(status="ok", message="Profile updated")


@users_blueprint.patch("/users/me/preferences")
@login_required
def update_preferences():
    current = get_current_session()
    if not current:
        return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401
    preferences = db.session.query(UserPreferences).filter_by(user_id=current.user_id).first()
    if not preferences:
        return jsonify(error={"code": "NOT_FOUND", "message": "Preferences not found"}), 404
    data = request.get_json(silent=True) or {}
    for key in ("theme", "language", "timezone", "notification_preferences", "accessibility_preferences", "dashboard_preferences"):
        if key in data:
            setattr(preferences, key, data[key])
    db.session.commit()
    return jsonify(status="ok", message="Preferences updated")


@users_blueprint.post("/account/deletion-request")
@login_required
def request_deletion():
    current = get_current_session()
    if not current:
        return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401
    existing = db.session.query(AccountDeletionRequest).filter_by(user_id=current.user_id).first()
    if existing and existing.status != "cancelled":
        return jsonify(status="ok", deletion_status=existing.status)
    if not existing:
        existing = AccountDeletionRequest(user_id=current.user_id)
        db.session.add(existing)
    else:
        existing.status = "pending"
    db.session.add(AuditLog(actor_user_id=current.user_id, target_user_id=current.user_id,
                            event_type="account.deletion_requested", outcome="success"))
    db.session.commit()
    return jsonify(status="ok", deletion_status=existing.status)


@users_blueprint.get("/account/deletion-request")
@login_required
def get_deletion_request():
    current = get_current_session()
    if not current:
        return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401
    existing = db.session.query(AccountDeletionRequest).filter_by(user_id=current.user_id).first()
    return jsonify(deletion_status=existing.status if existing else "none")
