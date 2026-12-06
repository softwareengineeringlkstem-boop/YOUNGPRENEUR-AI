# 31 Security Audit Logging

`AuditLog` identifies actor/target, event, outcome, correlation ID, safe JSON metadata and UTC creation time. Registration, login failures/success, verification, password reset/change and session actions add audit records.

Passwords, session tokens, reset/verification tokens and MFA codes must never enter audit metadata.