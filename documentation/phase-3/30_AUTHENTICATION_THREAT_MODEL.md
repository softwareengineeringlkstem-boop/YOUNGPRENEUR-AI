# 30 Authentication Threat Model

Threats include account enumeration, credential stuffing, session theft/fixation, CSRF, password-reset replay, verification replay, privilege escalation and profile overexposure. Controls include generic failures, hashed tokens, Argon2id, opaque sessions, CSRF, server authorization and audit events.

Critical gaps: production Redis session propagation, persistent rate-store, MFA and independent penetration testing.