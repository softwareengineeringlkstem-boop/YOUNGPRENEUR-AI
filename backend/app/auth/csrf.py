"""CSRF token support for same-origin browser API calls."""

from flask import Blueprint, jsonify
from flask_wtf.csrf import generate_csrf


csrf_blueprint = Blueprint("csrf", __name__)


@csrf_blueprint.get("/auth/csrf")
def csrf_token():
    return jsonify(csrf_token=generate_csrf())
