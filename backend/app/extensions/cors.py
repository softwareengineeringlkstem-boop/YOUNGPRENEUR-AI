"""CORS initialization helpers."""

from flask_cors import CORS


def init_cors(app):
    origins = [origin.strip() for origin in app.config["CORS_ORIGINS"].split(",") if origin.strip()]
    CORS(app, resources={r"/api/*": {"origins": origins}}, supports_credentials=True)
