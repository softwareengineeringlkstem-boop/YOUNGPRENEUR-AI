import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app import create_app


def test_health_endpoint():
    app = create_app("testing")
    app.config.update(TESTING=True)

    with app.test_client() as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.get_json() == {
        "status": "ok",
        "service": "YOUNGPRENEUR AI",
        "phase": "foundation",
    }


def test_backend_root_reports_api_location():
    app = create_app("testing")

    with app.test_client() as client:
        response = client.get("/")

    assert response.status_code == 200
    assert response.get_json() == {
        "name": "YOUNGPRENEUR_AI",
        "service": "YOUNGPRENEUR AI",
        "api": "/api/v1",
        "health": "/api/v1/health",
    }


def test_staging_requires_secret_key(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)

    try:
        create_app("staging")
    except RuntimeError as error:
        assert str(error) == "SECRET_KEY is required for staging and production"
    else:
        raise AssertionError("create_app('staging') unexpectedly started without SECRET_KEY")


def test_development_uses_local_sqlite_when_database_url_is_unset(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "")

    app = create_app("development")

    assert app.config["SQLALCHEMY_DATABASE_URI"] == "sqlite:///youngpreneur-ai-dev.sqlite3"


def test_production_still_requires_database_url(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("SECRET_KEY", "test-secret")

    try:
        create_app("production")
    except RuntimeError as error:
        assert str(error) == "DATABASE_URL is required"
    else:
        raise AssertionError("create_app('production') unexpectedly started without DATABASE_URL")


def test_ready_endpoint():
    app = create_app("testing")

    with app.test_client() as client:
        response = client.get("/api/v1/health/ready")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["status"] == "ready"
    assert payload["dependencies"]["redis"] == "disabled"


def test_system_info_has_no_secret_values():
    app = create_app("testing")

    with app.test_client() as client:
        response = client.get("/api/v1/system/info")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload == {
        "name": "YOUNGPRENEUR_AI",
        "version": "0.1.0",
        "environment": "testing",
        "api_version": "v1",
    }


def test_security_headers_are_applied():
    app = create_app("testing")
    with app.test_client() as client:
        response = client.get("/api/v1/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]
    assert "Strict-Transport-Security" not in response.headers
