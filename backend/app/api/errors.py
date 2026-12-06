"""Consistent public API error responses."""

from flask import jsonify


def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(error):
        return jsonify(error={"code": "NOT_FOUND", "message": "Resource not found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify(error={"code": "METHOD_NOT_ALLOWED", "message": "Method not allowed"}), 405

    @app.errorhandler(429)
    def too_many_requests(error):
        return jsonify(error={"code": "RATE_LIMITED", "message": "Too many requests"}), 429

    @app.errorhandler(Exception)
    def internal_error(error):
        if app.config.get("TESTING"):
            raise error
        app.logger.exception("Unhandled application error")
        return jsonify(error={"code": "INTERNAL_ERROR", "message": "An unexpected error occurred"}), 500
