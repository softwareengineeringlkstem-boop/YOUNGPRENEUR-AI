import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app import create_app
from app.extensions import db
from app.models import EmailVerificationToken, User


def test_registration_verification_login_profile():
    app = create_app("testing")
    with app.app_context():
        db.create_all()

    client = app.test_client()
    registration = client.post("/api/v1/auth/register", json={
        "first_name": "Amina", "last_name": "Mwangi", "display_name": "Amina M",
        "email": "amina@example.com", "password": "A-long-safe-passphrase",
        "confirm_password": "A-long-safe-passphrase", "country_code": "KE",
        "preferred_language": "en", "terms_accepted": True, "privacy_accepted": True,
    })
    assert registration.status_code == 201

    with app.app_context():
        user = db.session.query(User).filter_by(normalized_email="amina@example.com").one()
        token_record = db.session.query(EmailVerificationToken).filter_by(user_id=user.id).one()
        token = token_record.token_hash

    with app.app_context():
        from app.auth.tokens import create_token, token_hash
        raw_token = create_token()
        token_record = db.session.query(EmailVerificationToken).filter_by(user_id=user.id).first()
        token_record.token_hash = token_hash(raw_token)
        db.session.commit()

    verify = client.post("/api/v1/auth/verify-email", json={"token": raw_token})
    assert verify.status_code == 200

    login = client.post("/api/v1/auth/login", json={
        "email": "amina@example.com", "password": "A-long-safe-passphrase"
    })
    assert login.status_code == 200

    me = client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.get_json()["user"]["email"] == "amina@example.com"

    profile = client.patch("/api/v1/users/me", json={"display_name": "Amina Mwangi", "bio": "Learner"})
    assert profile.status_code == 200


def test_login_rejects_unknown_account_with_generic_error():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    client = app.test_client()
    response = client.post("/api/v1/auth/login", json={"email": "missing@example.com", "password": "missing-password"})
    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "INVALID_CREDENTIALS"
