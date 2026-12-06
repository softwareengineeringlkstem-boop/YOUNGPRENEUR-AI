"""Permission-scoped in-app notification APIs."""

import uuid
from datetime import datetime, timezone

from flask import Blueprint, jsonify

from ..auth.decorators import login_required
from ..auth.session_service import get_current_session
from ..extensions import db
from ..notifications.models import Notification


notifications_blueprint = Blueprint("notifications", __name__)


@notifications_blueprint.get("/notifications")
@login_required
def list_notifications():
    current = get_current_session()
    if not current:
        return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401
    rows = db.session.query(Notification).filter_by(user_id=current.user_id).order_by(Notification.created_at.desc()).limit(50).all()
    return jsonify(notifications=[{
        "id": str(row.id), "category": row.category, "title": row.title,
        "message": row.message, "link": row.link,
        "read": row.read_at is not None,
        "created_at": row.created_at.isoformat(),
    } for row in rows], unread_count=sum(1 for row in rows if row.read_at is None))


@notifications_blueprint.get("/notifications/unread-count")
@login_required
def unread_count():
    current = get_current_session()
    count = db.session.query(Notification).filter_by(user_id=current.user_id).filter(Notification.read_at.is_(None)).count()
    return jsonify(unread_count=count)


@notifications_blueprint.patch("/notifications/<notification_id>/read")
@login_required
def mark_read(notification_id):
    current = get_current_session()
    try:
        nid = uuid.UUID(notification_id)
    except ValueError:
        return jsonify(error={"code": "NOT_FOUND", "message": "Notification not found"}), 404
    row = db.session.get(Notification, nid)
    if not row or row.user_id != current.user_id:
        return jsonify(error={"code": "NOT_FOUND", "message": "Notification not found"}), 404
    if row.read_at is None:
        row.read_at = datetime.now(timezone.utc)
        db.session.commit()
    return jsonify(status="ok", unread_count=db.session.query(Notification).filter_by(user_id=current.user_id).filter(Notification.read_at.is_(None)).count())


@notifications_blueprint.post("/notifications/mark-all-read")
@login_required
def mark_all_read():
    current = get_current_session()
    db.session.query(Notification).filter_by(user_id=current.user_id).filter(Notification.read_at.is_(None)).update({"read_at": datetime.now(timezone.utc)}, synchronize_session=False)
    db.session.commit()
    return jsonify(status="ok", unread_count=0)
