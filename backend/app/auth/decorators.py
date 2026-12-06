"""Server-side session authorization decorators."""

from functools import wraps

from flask import jsonify, session


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id") or not session.get("session_id"):
            return jsonify(error={"code": "UNAUTHENTICATED", "message": "Authentication is required"}), 401
        return view(*args, **kwargs)
    return wrapped
