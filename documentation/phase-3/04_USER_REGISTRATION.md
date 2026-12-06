# 04 User Registration

`POST /api/v1/auth/register` validates Pydantic fields, terms/privacy acceptance and password policy, normalizes email, rejects duplicate normalized email safely, creates profile/preferences and creates a hashed verification token.

Frontend `frontend/register.html` submits required fields and terms/privacy acknowledgements. Backend is authoritative.