# 11 Email Change Workflow

Email change endpoints are not implemented in this phase. The profile API cannot directly change `email` or `email_verified_at`; these fields are protected. Future implementation requires reauthentication, old/new email verification and duplicate-email checks.