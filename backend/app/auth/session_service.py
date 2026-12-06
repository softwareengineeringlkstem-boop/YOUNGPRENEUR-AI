"""Opaque browser session references backed by database session records."""

import hashlib
import hmac
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from flask import request, session

from ..extensions import db
from ..models import UserSession


def create_session(user):
    opaque = secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + timedelta(hours=8)
    record = UserSession(
        user_id=user.id,
        session_token_hash=hashlib.sha256(opaque.encode()).hexdigest(),
        device_name=request.user_agent.platform or "Unknown device",
        browser_name=request.user_agent.browser or "Unknown browser",
        operating_system=request.user_agent.platform or None,
        ip_address_hash=hash_ip(request.remote_addr),
        expires_at=expires,
    )
    db.session.add(record)
    db.session.flush()
    session.clear()
    session["user_id"] = str(user.id)
    session["session_id"] = str(record.id)
    session["opaque_session"] = opaque
    session.permanent = True
    db.session.commit()
    return record


def hash_ip(address: str | None) -> str | None:
    if not address:
        return None
    return hashlib.sha256(address.encode("utf-8")).hexdigest()[:32]


def get_current_session():
    user_id = session.get("user_id")
    session_id = session.get("session_id")
    opaque = session.get("opaque_session")
    if not user_id or not session_id or not opaque:
        return None
    record = db.session.get(UserSession, uuid.UUID(session_id))
    if not record or record.user_id != uuid.UUID(user_id):
        return None
    if record.revoked_at is not None:
        return None
    expires_at = record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= datetime.now(timezone.utc):
        return None
    actual_hash = hashlib.sha256(opaque.encode()).hexdigest()
    if not hmac.compare_digest(record.session_token_hash, actual_hash):
        return None
    record.last_activity_at = datetime.now(timezone.utc)
    db.session.commit()
    return record


def revoke_session(record, reason="user_logout"):
    if record.revoked_at is None:
        record.revoked_at = datetime.now(timezone.utc)
        record.revocation_reason = reason
        db.session.commit()
