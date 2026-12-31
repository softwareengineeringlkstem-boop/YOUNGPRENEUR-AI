"""Cryptographically secure single-use token helpers."""

import hashlib
import secrets


def create_token() -> str:
    return secrets.token_urlsafe(32)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def normalize_email(email: str) -> str:
    return email.strip().lower()



def create_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"

def code_hash(user_id, code: str) -> str:
    return hashlib.sha256(f"{user_id}:{code}".encode("utf-8")).hexdigest()
