"""Argon2id password and validation helpers."""

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError


password_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=2,
    hash_len=32,
    salt_len=16,
)


def validate_password(password: str) -> list[str]:
    errors = []
    if len(password) < 12:
        errors.append("Password must be at least 12 characters.")
    if len(password) > 1024:
        errors.append("Password is too long.")
    if password.lower() in {"password", "password123", "youngpreneur"}:
        errors.append("Password is too common.")
    return errors


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password_hash: str, password: str) -> tuple[bool, bool]:
    try:
        valid = password_hasher.verify(password_hash, password)
        return valid, password_hasher.check_needs_rehash(password_hash)
    except VerifyMismatchError:
        return False, False
