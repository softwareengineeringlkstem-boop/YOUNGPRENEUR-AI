"""Registration, login and recovery APIs for Phase 3."""

import uuid
from datetime import datetime, timedelta, timezone

from email_validator import EmailNotValidError, validate_email
from flask import Blueprint, current_app, jsonify, request, session
from pydantic import ValidationError

from ..auth.decorators import login_required
from ..auth.email import AppEmailProvider, ConsoleEmailProvider
from ..auth.passwords import hash_password, validate_password, verify_password
from ..auth.session_service import create_session, get_current_session, revoke_session
from ..auth.tokens import code_hash, create_code, create_token, normalize_email, token_hash
from ..extensions import db
from ..extensions.limiter import limiter
from ..models import AuditLog, EmailVerificationToken, PasswordResetToken, User, UserPreferences, UserProfile, UserSession
from ..schemas.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
)


auth_blueprint = Blueprint("auth", __name__)
email_provider = ConsoleEmailProvider()


verification_email_provider = AppEmailProvider()


def send_verification_email(user):
    """Create a link token and a 6-digit code, store their hashes and email both."""
    token = create_token()
    code = create_code()
    now = datetime.now(timezone.utc)
    db.session.add(EmailVerificationToken(user_id=user.id, token_hash=token_hash(token),
                                          expires_at=now + timedelta(hours=24)))
    db.session.add(EmailVerificationToken(user_id=user.id, token_hash=code_hash(user.id, code),
                                          expires_at=now + timedelta(minutes=10)))
    db.session.commit()
    action_email(user, "Verify your YOUNGPRENEUR AI email",
                 "Welcome! Click the button to verify your email and continue to your dashboard.",
                 "verify-email.html", token, "Verify my email",
                 "The button works for 24 hours and the code for 10 minutes.", code=code)

def action_email(user, subject, intro, path, token, button, expiry, code=None):
    link = f"{current_app.config['FRONTEND_URL']}/{path}#token={token}"
    code_text = f"\n\nOr enter this code on the verification page: {code}" if code else ""
    text = f"{intro}\n\n{button}: {link}{code_text}\n\n{expiry} If you did not request this, ignore this email."
    code_html = (
        "<p>Or enter this code on the verification page:</p>"
        f"<p style='font-size:28px;letter-spacing:6px;font-weight:bold'>{code}</p>"
    ) if code else ""
    html = (
        f"<div style='font-family:Arial,sans-serif;max-width:480px'>"
        f"<h2>YOUNGPRENEUR AI</h2><p>{intro}</p>"
        f"<p><a href='{link}' style='display:inline-block;padding:12px 24px;background:#7040D8;"
        f"color:#fff;text-decoration:none;border-radius:8px;font-weight:bold'>{button}</a></p>"
        f"{code_html}"
        f"<p style='color:#555;font-size:13px'>Button not working? Copy this link into your browser:<br>{link}</p>"
        f"<p style='color:#555;font-size:13px'>{expiry} If you did not request this, ignore this email.</p></div>"
    )
    verification_email_provider.send(user.email, subject, text, html)

def pydantic_payload(model):
    try:
        return model.model_validate(request.get_json(silent=True) or {}), None
    except ValidationError as error:
        fields = {}
        for item in error.errors():
            field = item["loc"][0] if item["loc"] else "request"
            fields[str(field)] = item["msg"]
        return None, jsonify(error={"code": "VALIDATION_ERROR", "message": "Invalid request", "fields": fields})


def audit(actor_id, target_id, event_type, outcome, metadata=None):
    db.session.add(AuditLog(actor_user_id=actor_id, target_user_id=target_id, event_type=event_type, outcome=outcome, safe_metadata=metadata or {}))


@auth_blueprint.post("/auth/register")
@limiter.limit("5 per minute")
def register():
    payload, validation_error = pydantic_payload(RegisterRequest)
    if validation_error:
        return validation_error
    if not payload.terms_accepted or not payload.privacy_accepted:
        return jsonify(error={"code": "CONSENT_REQUIRED", "message": "Terms and privacy acknowledgement are required"}), 400

    password_errors = validate_password(payload.password)
    if password_errors:
        return jsonify(error={"code": "WEAK_PASSWORD", "message": "Invalid password", "fields": {"password": password_errors}}), 400

    try:
        valid_email = validate_email(payload.email, check_deliverability=False)
    except EmailNotValidError:
        return jsonify(error={"code": "INVALID_EMAIL", "message": "Invalid email address"}), 400

    normalized = normalize_email(valid_email.normalized)
    if db.session.query(User).filter_by(normalized_email=normalized).first():
        return jsonify(error={"code": "REGISTRATION_RECEIVED", "message": "If the registration is eligible, verification instructions will be provided."}), 200

    user = User(email=valid_email.normalized, normalized_email=normalized, password_hash=hash_password(payload.password), account_status="pending_verification")
    db.session.add(user)
    db.session.flush()
    db.session.add(UserProfile(
        user_id=user.id,
        first_name=payload.first_name,
        middle_name=payload.middle_name,
        last_name=payload.last_name,
        display_name=payload.display_name,
        country_code=payload.country_code,
        timezone=payload.timezone,
        preferred_language=payload.preferred_language,
        entrepreneur_category=payload.entrepreneur_category,
    ))
    db.session.add(UserPreferences(user_id=user.id, language=payload.preferred_language or "en", timezone=payload.timezone))

    token = create_token()
    db.session.add(EmailVerificationToken(user_id=user.id, token_hash=token_hash(token), expires_at=datetime.now(timezone.utc) + timedelta(hours=24)))
    audit(user.id, user.id, "auth.register", "success", {"email_verified": False})
    db.session.commit()

    email_provider.send(user.email, "Verify your YOUNGPRENEUR AI email",
                        "Use the Phase 3 verification flow in the application. A token was generated server-side.")
    
    audit(user.id, user.id, "auth.register", "success", {"email_verified": False})
    send_verification_email(user)
    
    return jsonify(status="ok", message="Registration received. Verify your email to continue."), 201


@auth_blueprint.post("/auth/verify-email")
def verify_email():
    data = request.get_json(silent=True) or {}
    token = data.get("token")
    if not isinstance(token, str) or len(token) < 32:
        return jsonify(error={"code": "INVALID_TOKEN", "message": "Verification token is invalid or expired"}), 400

    record = db.session.query(EmailVerificationToken).filter_by(token_hash=token_hash(token), used_at=None).first()
    if not record:
        return jsonify(error={"code": "INVALID_TOKEN", "message": "Verification token is invalid or expired"}), 400
    expires_at = record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= datetime.now(timezone.utc):
        return jsonify(error={"code": "INVALID_TOKEN", "message": "Verification token is invalid or expired"}), 400

    record.used_at = datetime.now(timezone.utc)
    user = db.session.get(User, record.user_id)
    if not user:
        db.session.rollback()
        return jsonify(error={"code": "INVALID_TOKEN", "message": "Verification token is invalid or expired"}), 400
    user.email_verified_at = datetime.now(timezone.utc)
    if user.account_status == "pending_verification":
        user.account_status = "active"
    audit(user.id, user.id, "auth.email_verified", "success")
    db.session.commit()

    if user.account_status != "active" or not user.is_active:
        return jsonify(status="ok", message="Email verified", signed_in=False)
    
    user.last_login_at = datetime.now(timezone.utc)
    create_session(user)
    return jsonify(status="ok", message="Email verified", signed_in=True)




@auth_blueprint.post("/auth/verify-code")
@limiter.limit("10 per minute")
def verify_code():
    data = request.get_json(silent=True) or {}
    code = str(data.get("code", "")).strip()
    invalid = jsonify(error={"code": "INVALID_CODE", "message": "That code is wrong or expired."}), 400
    try:
        email = normalize_email(validate_email(data.get("email", ""), check_deliverability=False).normalized)
    except EmailNotValidError:
        return invalid
    user = db.session.query(User).filter_by(normalized_email=email).first()
    if not user or not (code.isdigit() and len(code) == 6):
        return invalid

    since = datetime.now(timezone.utc) - timedelta(minutes=15)
    failures = db.session.query(AuditLog).filter(
        AuditLog.target_user_id == user.id, AuditLog.event_type == "auth.verify_code",
        AuditLog.outcome == "failure", AuditLog.created_at > since).count()
    if failures >= 5:
        return jsonify(error={"code": "TOO_MANY_ATTEMPTS",
                              "message": "Too many wrong codes. Wait 15 minutes or use the link in your email."}), 429

    record = db.session.query(EmailVerificationToken).filter_by(
        user_id=user.id, token_hash=code_hash(user.id, code), used_at=None).first()
    expires_at = record.expires_at if record else None
    if expires_at is not None and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if not record or expires_at <= datetime.now(timezone.utc):
        audit(user.id, user.id, "auth.verify_code", "failure")
        db.session.commit()
        return invalid

    now = datetime.now(timezone.utc)
    for pending in db.session.query(EmailVerificationToken).filter_by(user_id=user.id, used_at=None).all():
        pending.used_at = now
    user.email_verified_at = now
    if user.account_status == "pending_verification":
        user.account_status = "active"
    audit(user.id, user.id, "auth.email_verified", "success", {"method": "code"})
    db.session.commit()
    if user.account_status != "active" or not user.is_active:
        return jsonify(status="ok", message="Email verified", signed_in=False)
    user.last_login_at = now
    create_session(user)
    return jsonify(status="ok", message="Email verified", signed_in=True)



@auth_blueprint.post("/auth/resend-verification")
@limiter.limit("3 per minute")
def resend_verification():
    data = request.get_json(silent=True) or {}
    try:
        email = normalize_email(validate_email(data.get("email", ""), check_deliverability=False).normalized)
    except EmailNotValidError:
        return jsonify(status="ok", message="If eligible, verification instructions will be sent."), 200
    user = db.session.query(User).filter_by(normalized_email=email).first()

    if user and user.email_verified_at is None:
        audit(user.id, user.id, "auth.verification_resend", "success")
        send_verification_email(user)
    return jsonify(status="ok", message="If eligible, verification instructions will be sent."), 200


@auth_blueprint.post("/auth/login")
@limiter.limit("10 per minute")
def login():
    payload, validation_error = pydantic_payload(LoginRequest)
    if validation_error:
        return validation_error
    user = db.session.query(User).filter_by(normalized_email=normalize_email(payload.email)).first()
    if not user:
        audit(None, None, "auth.login", "failure", {"reason": "generic"})
        db.session.commit()
        return jsonify(error={"code": "INVALID_CREDENTIALS", "message": "Email or password is incorrect"}), 401

    valid, needs_rehash = verify_password(user.password_hash, payload.password)
    if not valid:
        audit(user.id, user.id, "auth.login", "failure", {"reason": "generic"})
        db.session.commit()
        return jsonify(error={"code": "INVALID_CREDENTIALS", "message": "Email or password is incorrect"}), 401

    if user.account_status == "pending_verification" and user.is_active:
        audit(user.id, user.id, "auth.login", "denied", {"account_state": user.account_status})
        send_verification_email(user)
        return jsonify(error={"code": "EMAIL_NOT_VERIFIED", "message": "Verify your email first. We sent you a new link."}), 403

    if user.account_status != "active" or not user.is_active:
        audit(user.id, user.id, "auth.login", "denied", {"account_state": user.account_status})
        db.session.commit()
        return jsonify(error={"code": "ACCOUNT_NOT_ACTIVE", "message": "Account cannot sign in"}), 403

    if needs_rehash:
        user.password_hash = hash_password(payload.password)
    user.last_login_at = datetime.now(timezone.utc)
    record = create_session(user)
    audit(user.id, user.id, "auth.login", "success", {"session_id": str(record.id)})
    db.session.commit()
    return jsonify(status="ok", user={"id": str(user.id), "email": user.email}, csrf_required=True)


@auth_blueprint.post("/auth/logout")
@login_required
def logout():
    record = get_current_session()
    if record:
        revoke_session(record, "user_logout")
    session.clear()
    return jsonify(status="ok", message="Signed out")


@auth_blueprint.get("/auth/me")
@login_required
def me():
    record = get_current_session()
    if not record:
        session.clear()
        return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401
    user = db.session.get(User, record.user_id)
    profile = db.session.query(UserProfile).filter_by(user_id=user.id).first()
    return jsonify(user={
        "id": str(user.id),
        "email": user.email,
        "email_verified": user.email_verified_at is not None,
        "account_status": user.account_status,
        "display_name": profile.display_name if profile else None,
    })


@auth_blueprint.post("/auth/forgot-password")
@limiter.limit("3 per minute")
def forgot_password():
    payload, validation_error = pydantic_payload(ForgotPasswordRequest)
    if validation_error:
        return validation_error
    user = db.session.query(User).filter_by(normalized_email=normalize_email(payload.email)).first()
    if user:
        token = create_token()
        db.session.add(PasswordResetToken(user_id=user.id, token_hash=token_hash(token),
                                          expires_at=datetime.now(timezone.utc) + timedelta(minutes=60)))
        db.session.commit()

        action_email(user, "Reset your YOUNGPRENEUR AI password",
                "We received a request to reset your password. Click the button to choose a new one.",
                "reset-password.html", token, "Reset my password", "This link expires in 60 minutes.")
        
    return jsonify(status="ok", message="If eligible, password reset instructions will be sent."), 200


@auth_blueprint.post("/auth/reset-password")
def reset_password():
    payload, validation_error = pydantic_payload(ResetPasswordRequest)
    if validation_error:
        return validation_error
    password_errors = validate_password(payload.password)
    if password_errors:
        return jsonify(error={"code": "WEAK_PASSWORD", "message": "Invalid password", "fields": {"password": password_errors}}), 400

    record = db.session.query(PasswordResetToken).filter_by(token_hash=token_hash(payload.token), used_at=None).first()
    if not record:
        return jsonify(error={"code": "INVALID_TOKEN", "message": "Reset token is invalid or expired"}), 400
    expires_at = record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= datetime.now(timezone.utc):
        return jsonify(error={"code": "INVALID_TOKEN", "message": "Reset token is invalid or expired"}), 400
    user = db.session.get(User, record.user_id)
    if not user:
        return jsonify(error={"code": "INVALID_TOKEN", "message": "Reset token is invalid or expired"}), 400

    record.used_at = datetime.now(timezone.utc)
    user.password_hash = hash_password(payload.password)
    for active in db.session.query(UserSession).filter_by(user_id=user.id).filter(UserSession.revoked_at.is_(None)).all():
        revoke_session(active, "password_reset")
    audit(user.id, user.id, "auth.password_reset", "success")
    db.session.commit()
    return jsonify(status="ok", message="Password reset completed")


@auth_blueprint.post("/auth/change-password")
@login_required
def change_password():
    payload, validation_error = pydantic_payload(ChangePasswordRequest)
    if validation_error:
        return validation_error
    current = get_current_session()
    if not current:
        session.clear()
        return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401
    user = db.session.get(User, current.user_id)
    valid, _ = verify_password(user.password_hash, payload.current_password)
    if not valid:
        return jsonify(error={"code": "INVALID_CREDENTIALS", "message": "Current password is incorrect"}), 403
    password_errors = validate_password(payload.password)
    if password_errors:
        return jsonify(error={"code": "WEAK_PASSWORD", "message": "Invalid password", "fields": {"password": password_errors}}), 400
    user.password_hash = hash_password(payload.password)
    audit(user.id, user.id, "auth.password_changed", "success")
    db.session.commit()
    return jsonify(status="ok", message="Password changed")


@auth_blueprint.get("/auth/sessions")
@login_required
def sessions():
    current = get_current_session()
    if not current:
        return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401
    rows = db.session.query(UserSession).filter_by(user_id=current.user_id).all()
    return jsonify(sessions=[{
        "id": str(row.id),
        "current": str(row.id) == str(current.id),
        "device_name": row.device_name,
        "browser_name": row.browser_name,
        "operating_system": row.operating_system,
        "created_at": row.created_at.isoformat(),
        "last_activity_at": row.last_activity_at.isoformat(),
        "expires_at": row.expires_at.isoformat(),
        "revoked": row.revoked_at is not None,
    } for row in rows])


@auth_blueprint.delete("/auth/sessions/<session_id>")
@login_required
def revoke_other_session(session_id):
    current = get_current_session()
    if not current:
        return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401
    try:
        target_id = uuid.UUID(session_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Session not found"}), 404
    target = db.session.get(UserSession, target_id)
    if not target or target.user_id != current.user_id:
        return jsonify(error={"code": "NOT_FOUND", "message": "Session not found"}), 404
    revoke_session(target, "user_revoked_session")
    audit(current.user_id, current.user_id, "auth.session_revoked", "success", {"session_id": session_id})
    db.session.commit()
    return jsonify(status="ok", message="Session revoked")


@auth_blueprint.post("/auth/logout-all")
@login_required
def logout_all():
    current = get_current_session()
    if not current:
        return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401
    for row in db.session.query(UserSession).filter_by(user_id=current.user_id).filter(UserSession.revoked_at.is_(None)).all():
        revoke_session(row, "logout_all")
    audit(current.user_id, current.user_id, "auth.logout_all", "success")
    session.clear()
    db.session.commit()
    return jsonify(status="ok", message="All sessions revoked")
