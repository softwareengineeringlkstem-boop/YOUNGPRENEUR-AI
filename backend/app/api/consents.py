"""Policy consent and guardian relationship foundation APIs."""

from datetime import datetime, timezone

from flask import Blueprint, jsonify, request, session

from ..auth.decorators import login_required
from ..auth.session_service import get_current_session
from ..extensions import db
from ..models import GuardianRelationship, UserConsent


consents_blueprint = Blueprint("consents", __name__)


@consents_blueprint.get("/consents")
@login_required
def list_consents():
    current = get_current_session()
    if not current:
        return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401
    rows = db.session.query(UserConsent).filter_by(user_id=current.user_id).all()
    return jsonify(consents=[{
        "id": str(row.id), "consent_type": row.consent_type, "status": row.status,
        "jurisdiction_code": row.jurisdiction_code,
        "accepted_at": row.accepted_at.isoformat(),
        "revoked_at": row.revoked_at.isoformat() if row.revoked_at else None,
    } for row in rows])


@consents_blueprint.post("/consents")
@login_required
def record_consent():
    current = get_current_session()
    data = request.get_json(silent=True) or {}
    consent_type = data.get("consent_type")
    jurisdiction = data.get("jurisdiction_code")
    if not isinstance(consent_type, str) or consent_type not in {"terms", "privacy", "ai_usage", "marketing", "guardian"}:
        return jsonify(error={"code": "INVALID_CONSENT", "message": "Consent type is not recognized"}), 400
    if consent_type == "marketing":
        if data.get("accepted") is not True:
            return jsonify(status="ok", message="Marketing consent remains declined")
    row = UserConsent(user_id=current.user_id, consent_type=consent_type,
                      jurisdiction_code=jurisdiction if isinstance(jurisdiction, str) else None,
                      status="accepted")
    db.session.add(row)
    db.session.commit()
    return jsonify(status="ok", consent_id=str(row.id))


@consents_blueprint.delete("/consents/<consent_id>")
@login_required
def revoke_consent(consent_id):
    current = get_current_session()
    try:
        import uuid
        target_id = uuid.UUID(consent_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Consent not found"}), 404
    row = db.session.get(UserConsent, target_id)
    if not row or row.user_id != current.user_id:
        return jsonify(error={"code": "NOT_FOUND", "message": "Consent not found"}), 404
    row.status = "revoked"
    row.revoked_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify(status="ok", message="Consent revoked")


@consents_blueprint.get("/guardians/relationships")
@login_required
def guardian_relationships():
    current = get_current_session()
    if not current:
        return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401
    rows = db.session.query(GuardianRelationship).filter(
        (GuardianRelationship.minor_user_id == current.user_id) |
        (GuardianRelationship.guardian_user_id == current.user_id)
    ).all()
    return jsonify(relationships=[{
        "id": str(row.id), "status": row.status,
        "minor_user_id": str(row.minor_user_id), "guardian_user_id": str(row.guardian_user_id),
        "permissions": row.permissions,
    } for row in rows])
