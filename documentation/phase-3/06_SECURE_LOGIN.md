# 06 Secure Login

`POST /api/v1/auth/login` validates credentials, verifies Argon2id and rejects inactive/unverified/suspended accounts. Login failures use a generic credential response and server audit outcome.

Unknown-account login is tested. MFA, account lockout and Redis rate-store escalation remain incomplete or environment dependent.