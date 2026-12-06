# 02 Authentication Architecture

Browser authentication uses Flask signed-cookie sessions plus database `UserSession` records and opaque session references. Sessions are HTTP-only, same-site Lax and secure in staging/production. Logout and revocation invalidate records and clear browser state.

All protected APIs derive identity from the server session. CSRF protection is enabled outside testing. Passwords use Argon2id. Verification/reset tokens are SHA-256 hashed before database storage.

Production Redis-backed session storage and mobile standards-based API authentication remain future infrastructure decisions.