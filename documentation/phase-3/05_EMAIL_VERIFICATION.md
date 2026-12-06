# 05 Email Verification

A 32-byte URL-safe token is generated; only SHA-256 of the token is stored. Tokens expire after 24 hours and are single-use. `/verify-email` and `/resend-verification` implement the workflow.

Email delivery uses `ConsoleEmailProvider`; it only generates mock status and makes no external delivery claim.