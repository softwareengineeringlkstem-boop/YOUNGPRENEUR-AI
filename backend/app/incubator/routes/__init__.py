"""Incubator REST API blueprint and route registration."""

from flask import Blueprint

incubator_blueprint = Blueprint("incubator", __name__)

from . import project_routes, workflow_routes, ai_routes, programme_routes  # noqa: E402,F401
