"""Phase 19 community and platform-administration REST APIs."""

import uuid
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request
from sqlalchemy import or_

from ..auth.session_service import get_current_session
from ..extensions import db
from ..models import (
    User, UserProfile, PlatformRole, UserPlatformRole,
    PlatformPermission, PlatformRolePermission, AuditLog,
)
from ..notifications.models import Notification
from ..organizations.models import Organization
from .models import (
    CommunityProfile, CommunityConnection, CommunityFollow, CommunityBlock,
    CommunityGroup, CommunityGroupMembership, CommunityPost, CommunityComment,
    CommunityPostReaction, CommunityReport, CommunityModerationAction, SupportTicket,
)

community_blueprint = Blueprint("community", __name__)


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


def _error(code, message, status):
    return jsonify(error={"code": code, "message": message}), status


def _text(value, field, limit=180, required=True):
    if not isinstance(value, str):
        return None, f"{field} must be text"
    value = value.strip()
    if required and not value:
        return None, f"{field} is required"
    if len(value) > limit:
        return None, f"{field} must be at most {limit} characters"
    return value, None


def _current_user():
    current = get_current_session()
    if not current:
        return None, _error("UNAUTHENTICATED", "Authentication is required", 401)
    user = db.session.get(User, current.user_id)
    if not user or not user.is_active or user.deleted_at:
        return None, _error("UNAUTHENTICATED", "Authentication is required", 401)
    return user, None


def _platform_role_codes(user_id):
    rows = db.session.query(PlatformRole.code).join(
        UserPlatformRole, PlatformRole.id == UserPlatformRole.role_id
    ).filter(UserPlatformRole.user_id == user_id).all()
    return {row.code for row in rows}


def _platform_permission(user_id, permission_code):
    role_codes = _platform_role_codes(user_id)
    if "platform_super_admin" in role_codes:
        return True
    if "platform_admin" in role_codes:
        return permission_code in {
            "analytics.view", "platform.user.read", "platform.user.manage",
            "platform.role.manage", "platform.audit.read", "posts.moderate",
            "users.manage", "users.suspend", "support.manage",
        }
    if "platform_moderator" in role_codes:
        return permission_code in {"posts.moderate", "community.manage"}
    if "platform_support" in role_codes:
        return permission_code in {"support.manage", "platform.user.read"}
    return db.session.query(PlatformRolePermission.id).join(
        PlatformRole, PlatformRolePermission.role_id == PlatformRole.id
    ).join(
        PlatformPermission, PlatformRolePermission.permission_id == PlatformPermission.id
    ).join(
        UserPlatformRole, UserPlatformRole.role_id == PlatformRole.id
    ).filter(
        UserPlatformRole.user_id == user_id,
        PlatformPermission.code == permission_code,
    ).first() is not None


def _require_platform_permission(permission_code):
    user, error = _current_user()
    if error:
        return None, error
    if not _platform_permission(user.id, permission_code):
        return None, _error("FORBIDDEN", "Platform permission is required", 403)
    return user, None


def _audit(actor_id, event_type, outcome="success", target_id=None, metadata=None):
    db.session.add(AuditLog(
        actor_user_id=actor_id,
        target_user_id=target_id,
        event_type=event_type,
        outcome=outcome,
        safe_metadata=metadata or {},
    ))


@community_blueprint.route("/community/profile", methods=["GET", "PUT"])
def profile():
    user, error = _current_user()
    if error:
        return error
    row = db.session.query(CommunityProfile).filter_by(user_id=user.id).first()
    if request.method == "GET":
        if not row:
            base_profile = db.session.query(UserProfile).filter_by(user_id=user.id).first()
            return jsonify(profile={
                "display_name": base_profile.display_name if base_profile else user.email,
                "status": "not_configured",
            })
        return jsonify(profile={
            "id": str(row.id), "username": row.username,
            "display_name": row.display_name, "bio": row.bio,
            "country_code": row.country_code, "city": row.city,
            "interests": row.interests, "skills": row.skills,
            "needs_help_with": row.needs_help_with,
            "can_help_with": row.can_help_with,
            "visibility": row.visibility,
            "mentorship_available": row.mentorship_available,
            "status": row.status,
        })
    data, error = _body()
    if error:
        return error
    display_name, issue = _text(data.get("display_name"), "display_name", 120)
    if issue:
        base_profile = db.session.query(UserProfile).filter_by(user_id=user.id).first()
        display_name = base_profile.display_name if base_profile else user.email
    username = str(data.get("username") or "").strip().lower()[:64] or None
    if username:
        if not username.replace("_", "").replace("-", "").isalnum():
            return _error("VALIDATION_ERROR", "username may contain only letters, numbers, hyphen or underscore", 400)
        existing = db.session.query(CommunityProfile).filter(
            CommunityProfile.username == username,
            CommunityProfile.user_id != user.id,
        ).first()
        if existing:
            return _error("CONFLICT", "Username is already used", 409)
    for field in ("interests", "skills", "needs_help_with", "can_help_with"):
        if field in data and not isinstance(data[field], list):
            return _error("VALIDATION_ERROR", f"{field} must be a list", 400)
    visibility = data.get("visibility", "public")
    if visibility not in {"public", "connections", "private"}:
        return _error("VALIDATION_ERROR", "Invalid profile visibility", 400)
    if not row:
        row = CommunityProfile(user_id=user.id, display_name=display_name)
        db.session.add(row)
        db.session.flush()
    row.display_name = display_name
    row.username = username
    row.bio = str(data.get("bio") or "")[:4000] or None
    row.country_code = str(data.get("country_code") or "")[:2] or None
    row.city = str(data.get("city") or "")[:120] or None
    for field in ("interests", "skills", "needs_help_with", "can_help_with"):
        if field in data:
            setattr(row, field, data[field][:50])
    row.visibility = visibility
    row.mentorship_available = bool(data.get("mentorship_available", False))
    _audit(user.id, "community_profile_updated")
    db.session.commit()
    return jsonify(profile={"id": str(row.id), "username": row.username,
                            "display_name": row.display_name, "visibility": row.visibility})


@community_blueprint.route("/community/users", methods=["GET"])
def users():
    user, error = _current_user()
    if error:
        return error
    search = (request.args.get("search") or "").strip().lower()[:120]
    limit = min(max(int(request.args.get("limit", 30) or 30), 1), 100)
    query = db.session.query(CommunityProfile).filter(
        CommunityProfile.status == "active",
        CommunityProfile.visibility == "public",
        CommunityProfile.user_id != user.id,
    )
    if search:
        query = query.filter(or_(
            CommunityProfile.display_name.ilike(f"%{search}%"),
            CommunityProfile.username.ilike(f"%{search}%"),
        ))
    rows = query.order_by(CommunityProfile.updated_at.desc()).limit(limit).all()
    blocked_ids = {r.blocked_id for r in db.session.query(CommunityBlock).filter_by(blocker_id=user.id).all()}
    rows = [row for row in rows if row.user_id not in blocked_ids]
    return jsonify(users=[{
        "id": str(row.user_id), "username": row.username,
        "display_name": row.display_name, "bio": row.bio,
        "country_code": row.country_code, "interests": row.interests,
        "skills": row.skills, "mentorship_available": row.mentorship_available,
    } for row in rows])


@community_blueprint.post("/community/connections/request")
def connection_request():
    data, error = _body()
    if error:
        return error
    user, error = _current_user()
    if error:
        return error
    recipient_id = _uuid(data.get("recipient_id"))
    if not recipient_id or recipient_id == user.id:
        return _error("VALIDATION_ERROR", "A valid recipient is required", 400)
    recipient = db.session.get(User, recipient_id)
    if not recipient or not recipient.is_active:
        return _error("NOT_FOUND", "User not found", 404)
    if db.session.query(CommunityBlock).filter(
        or_(
            (CommunityBlock.blocker_id == user.id) & (CommunityBlock.blocked_id == recipient_id),
            (CommunityBlock.blocker_id == recipient_id) & (CommunityBlock.blocked_id == user.id),
        )
    ).first():
        return _error("FORBIDDEN", "Connection is blocked", 403)
    existing = db.session.query(CommunityConnection).filter(
        or_(
            (CommunityConnection.requester_id == user.id) & (CommunityConnection.recipient_id == recipient_id),
            (CommunityConnection.requester_id == recipient_id) & (CommunityConnection.recipient_id == user.id),
        )
    ).first()
    if existing:
        return _error("CONFLICT", "A connection request already exists", 409)
    row = CommunityConnection(requester_id=user.id, recipient_id=recipient_id)
    db.session.add(row)
    db.session.add(Notification(
        user_id=recipient_id, category="community",
        title="New community connection request",
        message="You have received a new community connection request.",
        link="/community.html",
    ))
    _audit(user.id, "community_connection_requested", target_id=recipient_id)
    db.session.commit()
    return jsonify(connection={"id": str(row.id), "status": row.status}), 201


@community_blueprint.post("/community/connections/<connection_id>/accept")
def accept_connection(connection_id):
    uid = _uuid(connection_id)
    row = db.session.query(CommunityConnection).filter_by(id=uid).first() if uid else None
    if not row:
        return _error("NOT_FOUND", "Connection request not found", 404)
    user, error = _current_user()
    if error:
        return error
    if row.recipient_id != user.id or row.status != "pending":
        return _error("FORBIDDEN", "This connection request cannot be accepted", 403)
    row.status = "accepted"
    row.resolved_at = datetime.now(timezone.utc)
    _audit(user.id, "community_connection_accepted", target_id=row.requester_id)
    db.session.commit()
    return jsonify(connection={"id": str(row.id), "status": row.status})


@community_blueprint.post("/community/users/<target_id>/follow")
def follow(target_id):
    target_uuid = _uuid(target_id)
    user, error = _current_user()
    if error:
        return error
    if not target_uuid or target_uuid == user.id:
        return _error("VALIDATION_ERROR", "A valid target is required", 400)
    if not db.session.get(User, target_uuid):
        return _error("NOT_FOUND", "User not found", 404)
    if db.session.query(CommunityFollow).filter_by(follower_id=user.id, following_id=target_uuid).first():
        return _error("CONFLICT", "Already following", 409)
    row = CommunityFollow(follower_id=user.id, following_id=target_uuid)
    db.session.add(row)
    db.session.commit()
    return jsonify(follow={"id": str(row.id)}), 201


@community_blueprint.delete("/community/users/<target_id>/follow")
def unfollow(target_id):
    target_uuid = _uuid(target_id)
    user, error = _current_user()
    if error:
        return error
    row = db.session.query(CommunityFollow).filter_by(follower_id=user.id, following_id=target_uuid).first()
    if not row:
        return _error("NOT_FOUND", "Follow record not found", 404)
    db.session.delete(row)
    db.session.commit()
    return jsonify(status="ok")


@community_blueprint.post("/community/users/<target_id>/block")
def block_user(target_id):
    target_uuid = _uuid(target_id)
    user, error = _current_user()
    if error:
        return error
    if not target_uuid or target_uuid == user.id:
        return _error("VALIDATION_ERROR", "A valid target is required", 400)
    if db.session.query(CommunityBlock).filter_by(blocker_id=user.id, blocked_id=target_uuid).first():
        return _error("CONFLICT", "Already blocked", 409)
    db.session.add(CommunityBlock(blocker_id=user.id, blocked_id=target_uuid))
    db.session.query(CommunityConnection).filter(
        or_(
            (CommunityConnection.requester_id == user.id) & (CommunityConnection.recipient_id == target_uuid),
            (CommunityConnection.requester_id == target_uuid) & (CommunityConnection.recipient_id == user.id),
        )
    ).delete(synchronize_session=False)
    _audit(user.id, "community_user_blocked", target_id=target_uuid)
    db.session.commit()
    return jsonify(status="blocked"), 201


@community_blueprint.route("/community/groups", methods=["GET", "POST"])
def groups():
    user, error = _current_user()
    if error:
        return error
    if request.method == "GET":
        rows = db.session.query(CommunityGroup).filter_by(status="active").filter(
            CommunityGroup.visibility.in_(["public", "organisation"])
        ).order_by(CommunityGroup.created_at.desc()).limit(100).all()
        return jsonify(groups=[{
            "id": str(r.id), "name": r.name, "description": r.description,
            "category": r.category, "visibility": r.visibility,
        } for r in rows])
    data, error = _body()
    if error:
        return error
    name, issue = _text(data.get("name"), "name")
    if issue:
        return _error("VALIDATION_ERROR", issue, 400)
    visibility = data.get("visibility", "public")
    if visibility not in {"public", "private", "invite_only", "organisation", "programme"}:
        return _error("VALIDATION_ERROR", "Invalid group visibility", 400)
    rules = data.get("rules", [])
    if not isinstance(rules, list):
        return _error("VALIDATION_ERROR", "rules must be a list", 400)
    row = CommunityGroup(
        owner_user_id=user.id, name=name,
        description=str(data.get("description") or "")[:8000] or None,
        category=str(data.get("category") or "")[:64] or None,
        visibility=visibility, rules=rules,
    )
    db.session.add(row)
    db.session.flush()
    db.session.add(CommunityGroupMembership(
        group_id=row.id, user_id=user.id, role="owner", status="active",
    ))
    _audit(user.id, "community_group_created", target_id=row.id)
    db.session.commit()
    return jsonify(group={"id": str(row.id), "name": row.name,
                          "visibility": row.visibility,
                          "status": row.status}), 201


@community_blueprint.post("/community/groups/<group_id>/join")
def join_group(group_id):
    gid = _uuid(group_id)
    group = db.session.query(CommunityGroup).filter_by(id=gid, status="active").first() if gid else None
    if not group:
        return _error("NOT_FOUND", "Group not found", 404)
    user, error = _current_user()
    if error:
        return error
    existing = db.session.query(CommunityGroupMembership).filter_by(group_id=group.id, user_id=user.id).first()
    if existing:
        return _error("CONFLICT", "Already joined or awaiting approval", 409)
    status = "pending" if group.visibility in {"private", "invite_only"} else "active"
    row = CommunityGroupMembership(
        group_id=group.id, user_id=user.id,
        role="member", status=status,
    )
    db.session.add(row)
    db.session.commit()
    return jsonify(membership={"id": str(row.id), "status": row.status}), 201


@community_blueprint.route("/community/feed", methods=["GET"])
def feed():
    user, error = _current_user()
    if error:
        return error
    limit = min(max(int(request.args.get("limit", 30) or 30), 1), 100)
    blocked_ids = {r.blocked_id for r in db.session.query(CommunityBlock).filter_by(blocker_id=user.id).all()}
    query = db.session.query(CommunityPost).filter(
        CommunityPost.status == "published",
        CommunityPost.visibility.in_(["public"]),
        CommunityPost.moderation_status == "clear",
        CommunityPost.author_user_id.notin_(blocked_ids) if blocked_ids else True,
    )
    rows = query.order_by(CommunityPost.created_at.desc()).limit(limit).all()
    return jsonify(posts=[{
        "id": str(r.id), "author_user_id": str(r.author_user_id),
        "group_id": str(r.group_id) if r.group_id else None,
        "content": r.content, "visibility": r.visibility,
        "created_at": r.created_at.isoformat(),
    } for r in rows])


@community_blueprint.route("/community/posts", methods=["POST"])
def create_post():
    data, error = _body()
    if error:
        return error
    user, error = _current_user()
    if error:
        return error
    content, issue = _text(data.get("content"), "content", 8000)
    if issue:
        return _error("VALIDATION_ERROR", issue, 400)
    visibility = data.get("visibility", "public")
    if visibility not in {"public", "connections", "private", "group"}:
        return _error("VALIDATION_ERROR", "Invalid post visibility", 400)
    group_id = _uuid(data.get("group_id")) if data.get("group_id") else None
    if group_id:
        membership = db.session.query(CommunityGroupMembership).filter_by(
            group_id=group_id, user_id=user.id, status="active"
        ).first()
        if not membership:
            return _error("FORBIDDEN", "Active group membership is required", 403)
    row = CommunityPost(
        author_user_id=user.id, group_id=group_id,
        content=content, visibility=visibility,
    )
    db.session.add(row)
    db.session.flush()
    _audit(user.id, "community_post_created", target_id=row.id)
    db.session.commit()
    return jsonify(post={"id": str(row.id), "status": row.status,
                         "moderation_status": row.moderation_status}), 201


@community_blueprint.post("/community/posts/<post_id>/comments")
def create_comment(post_id):
    data, error = _body()
    if error:
        return error
    pid = _uuid(post_id)
    post = db.session.query(CommunityPost).filter_by(id=pid, status="published").first() if pid else None
    if not post:
        return _error("NOT_FOUND", "Post not found", 404)
    user, error = _current_user()
    if error:
        return error
    content, issue = _text(data.get("content"), "content", 4000)
    if issue:
        return _error("VALIDATION_ERROR", issue, 400)
    parent_id = _uuid(data.get("parent_id")) if data.get("parent_id") else None
    if parent_id:
        parent = db.session.query(CommunityComment).filter_by(id=parent_id, post_id=post.id, status="published").first()
        if not parent:
            return _error("NOT_FOUND", "Parent comment not found", 404)
    row = CommunityComment(post_id=post.id, author_user_id=user.id,
                           parent_id=parent_id, content=content)
    db.session.add(row)
    db.session.commit()
    return jsonify(comment={"id": str(row.id), "status": row.status}), 201


@community_blueprint.post("/community/posts/<post_id>/reactions")
def react(post_id):
    data, error = _body()
    if error:
        return error
    pid = _uuid(post_id)
    post = db.session.query(CommunityPost).filter_by(id=pid, status="published").first() if pid else None
    if not post:
        return _error("NOT_FOUND", "Post not found", 404)
    user, error = _current_user()
    if error:
        return error
    reaction, issue = _text(data.get("reaction"), "reaction", 32)
    if issue or reaction not in {"like", "celebrate", "support", "insightful", "interesting", "helpful"}:
        return _error("VALIDATION_ERROR", "Invalid reaction", 400)
    existing = db.session.query(CommunityPostReaction).filter_by(
        post_id=post.id, user_id=user.id, reaction=reaction
    ).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        return jsonify(reaction={"reaction": reaction, "removed": True})
    row = CommunityPostReaction(post_id=post.id, user_id=user.id, reaction=reaction)
    db.session.add(row)
    db.session.commit()
    return jsonify(reaction={"id": str(row.id), "reaction": reaction}), 201


@community_blueprint.post("/community/reports")
def create_report():
    data, error = _body()
    if error:
        return error
    user, error = _current_user()
    if error:
        return error
    target_id = _uuid(data.get("target_id"))
    target_type = str(data.get("target_type") or "")[:32]
    category = str(data.get("category") or "")[:48]
    description, issue = _text(data.get("description"), "description", 4000)
    if not target_id or target_type not in {"profile", "post", "comment", "message", "group", "mentor", "event", "opportunity", "resource"}:
        return _error("VALIDATION_ERROR", "Valid target_type and target_id are required", 400)
    if issue or not category:
        return _error("VALIDATION_ERROR", issue or "category is required", 400)
    row = CommunityReport(
        reporter_user_id=user.id, target_type=target_type,
        target_id=target_id, category=category,
        description=description, priority=str(data.get("priority") or "normal")[:16],
    )
    db.session.add(row)
    db.session.flush()
    _audit(user.id, "community_report_created", target_id=row.id)
    db.session.commit()
    return jsonify(report={"id": str(row.id), "status": row.status}), 201


@community_blueprint.get("/community/moderation/queue")
def moderation_queue():
    moderator, error = _require_platform_permission("posts.moderate")
    if error:
        return error
    rows = db.session.query(CommunityReport).filter(
        CommunityReport.status.in_(["open", "assigned", "investigating"])
    ).order_by(
        CommunityReport.priority.desc(),
        CommunityReport.created_at.asc(),
    ).limit(100).all()
    return jsonify(reports=[{
        "id": str(r.id), "target_type": r.target_type,
        "target_id": str(r.target_id), "category": r.category,
        "priority": r.priority, "status": r.status,
        "assigned_moderator_id": str(r.assigned_moderator_id) if r.assigned_moderator_id else None,
        "created_at": r.created_at.isoformat(),
    } for r in rows])


@community_blueprint.post("/community/moderation/cases/<report_id>/actions")
def moderation_action(report_id):
    data, error = _body()
    if error:
        return error
    moderator, error = _require_platform_permission("posts.moderate")
    if error:
        return error
    rid = _uuid(report_id)
    report = db.session.query(CommunityReport).filter_by(id=rid).first() if rid else None
    if not report:
        return _error("NOT_FOUND", "Moderation report not found", 404)
    action = str(data.get("action") or "")[:48]
    allowed = {"no_action", "warning", "content_removal", "content_restriction",
               "posting_restriction", "messaging_restriction", "group_removal",
               "temporary_suspension", "permanent_suspension", "listing_removal"}
    if action not in allowed:
        return _error("VALIDATION_ERROR", "Invalid moderation action", 400)
    reason, issue = _text(data.get("reason"), "reason", 4000)
    if issue:
        return _error("VALIDATION_ERROR", issue, 400)
    if action in {"permanent_suspension", "temporary_suspension"}:
        if not _platform_permission(moderator.id, "users.suspend"):
            return _error("FORBIDDEN", "Suspension permission is required", 403)
    row = CommunityModerationAction(
        report_id=report.id, moderator_user_id=moderator.id,
        action=action, reason=reason,
    )
    db.session.add(row)
    report.status = "resolved"
    report.assigned_moderator_id = moderator.id
    report.resolution = reason
    report.resolved_at = datetime.now(timezone.utc)
    if action == "content_removal" and report.target_type == "post":
        post = db.session.get(CommunityPost, report.target_id)
        if post:
            post.status = "removed"
            post.moderation_status = "removed"
    _audit(moderator.id, "community_moderation_action", target_id=report.id,
           metadata={"action": action, "target_type": report.target_type})
    db.session.commit()
    db.session.add(Notification(
        user_id=report.reporter_user_id, category="moderation",
        title="Community report resolved",
        message="Your community report has received a moderation decision.",
        link="/community.html",
    ))
    db.session.commit()
    return jsonify(action={"id": str(row.id), "action": row.action,
                           "report_status": report.status})


@community_blueprint.post("/community/moderation/cases/<report_id>/appeals")
def appeal_moderation(report_id):
    data, error = _body()
    if error:
        return error
    user, error = _current_user()
    if error:
        return error
    rid = _uuid(report_id)
    report = db.session.query(CommunityReport).filter_by(id=rid).first() if rid else None
    if not report:
        return _error("NOT_FOUND", "Moderation report not found", 404)
    action = db.session.query(CommunityModerationAction).filter_by(report_id=report.id).order_by(
        CommunityModerationAction.created_at.desc()
    ).first()
    if not action:
        return _error("CONFLICT", "No moderation decision is available to appeal", 409)
    if action.appeal_status != "not_appealed":
        return _error("CONFLICT", "An appeal has already been submitted", 409)
    appeal_text, issue = _text(data.get("appeal_text"), "appeal_text", 4000)
    if issue:
        return _error("VALIDATION_ERROR", issue, 400)
    action.appeal_status = "pending"
    action.appeal_text = appeal_text
    _audit(user.id, "community_moderation_appeal_submitted", target_id=action.id)
    db.session.commit()
    return jsonify(appeal={"status": action.appeal_status})


@community_blueprint.route("/support/tickets", methods=["GET", "POST"])
def support_tickets():
    user, error = _current_user()
    if error:
        return error
    if request.method == "POST":
        data, error = _body()
        if error:
            return error
        category, issue = _text(data.get("category"), "category", 48)
        subject, issue2 = _text(data.get("subject"), "subject")
        description, issue3 = _text(data.get("description"), "description", 8000)
        if issue or issue2 or issue3:
            return _error("VALIDATION_ERROR", issue or issue2 or issue3, 400)
        row = SupportTicket(
            requester_user_id=user.id, category=category,
            subject=subject, description=description,
        )
        db.session.add(row)
        db.session.flush()
        _audit(user.id, "support_ticket_created", target_id=row.id)
        db.session.commit()
        return jsonify(ticket={"id": str(row.id), "status": row.status}), 201
    is_support = _platform_permission(user.id, "support.manage")
    if is_support:
        rows = db.session.query(SupportTicket).order_by(SupportTicket.created_at.desc()).limit(100).all()
    else:
        rows = db.session.query(SupportTicket).filter_by(requester_user_id=user.id).order_by(
            SupportTicket.created_at.desc()
        ).limit(100).all()
    return jsonify(tickets=[{
        "id": str(r.id), "category": r.category, "subject": r.subject,
        "priority": r.priority, "status": r.status,
        "created_at": r.created_at.isoformat(),
    } for r in rows])


@community_blueprint.get("/platform-admin/dashboard")
def platform_dashboard():
    admin, error = _require_platform_permission("analytics.view")
    if error:
        return error
    open_reports = db.session.query(CommunityReport).filter(
        CommunityReport.status.in_(["open", "assigned", "investigating"])
    ).count()
    open_tickets = db.session.query(SupportTicket).filter(
        SupportTicket.status.in_(["open", "assigned", "in_progress", "awaiting_user", "escalated"])
    ).count()
    now = datetime.now(timezone.utc)
    return jsonify(dashboard={
        "registered_users": db.session.query(User).filter(User.deleted_at.is_(None)).count(),
        "active_users": db.session.query(User).filter_by(is_active=True).filter(User.deleted_at.is_(None)).count(),
        "community_profiles": db.session.query(CommunityProfile).count(),
        "groups": db.session.query(CommunityGroup).filter_by(status="active").count(),
        "posts": db.session.query(CommunityPost).filter_by(status="published").count(),
        "open_moderation_reports": open_reports,
        "open_support_tickets": open_tickets,
        "organisations": db.session.query(Organization).count(),
        "calculated_at": now.isoformat(),
        "data_sources": ["users", "community_profiles", "community_groups", "community_posts",
                         "community_reports", "support_tickets", "organizations"],
    })


@community_blueprint.get("/platform-admin/users")
def platform_users():
    admin, error = _require_platform_permission("platform.user.read")
    if error:
        return error
    search = (request.args.get("search") or "").strip().lower()[:120]
    query = db.session.query(User).filter(User.deleted_at.is_(None))
    if search:
        query = query.filter(or_(User.email.ilike(f"%{search}%"),
                                 User.normalized_email.ilike(f"%{search}%")))
    rows = query.order_by(User.created_at.desc()).limit(100).all()
    return jsonify(users=[{
        "id": str(r.id), "email": r.email, "account_status": r.account_status,
        "is_active": r.is_active, "created_at": r.created_at.isoformat(),
    } for r in rows])


@community_blueprint.post("/platform-admin/users/<target_id>/suspend")
def suspend_user(target_id):
    data, error = _body()
    if error:
        return error
    admin, error = _require_platform_permission("users.suspend")
    if error:
        return error
    tid = _uuid(target_id)
    target = db.session.get(User, tid) if tid else None
    if not target:
        return _error("NOT_FOUND", "User not found", 404)
    if target.id == admin.id:
        return _error("FORBIDDEN", "Administrators cannot suspend their own account", 403)
    reason, issue = _text(data.get("reason"), "reason", 4000)
    if issue:
        return _error("VALIDATION_ERROR", issue, 400)
    target.is_active = False
    target.account_status = "suspended"
    _audit(admin.id, "platform_user_suspended", target_id=target.id,
           metadata={"reason": reason})
    db.session.commit()
    return jsonify(user={"id": str(target.id), "is_active": target.is_active,
                         "account_status": target.account_status})


@community_blueprint.get("/platform-admin/audit-logs")
def platform_audit():
    admin, error = _require_platform_permission("platform.audit.read")
    if error:
        return error
    rows = db.session.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(200).all()
    return jsonify(audit=[{
        "id": str(r.id), "actor_user_id": str(r.actor_user_id) if r.actor_user_id else None,
        "target_user_id": str(r.target_user_id) if r.target_user_id else None,
        "event_type": r.event_type, "outcome": r.outcome,
        "safe_metadata": r.safe_metadata,
        "created_at": r.created_at.isoformat(),
    } for r in rows])
