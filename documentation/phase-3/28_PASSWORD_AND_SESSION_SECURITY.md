# 28 Password and Session Security

Passwords use Argon2id. Verification/reset tokens are hashed. Browser sessions use HttpOnly cookies, Lax same-site in development and secure-cookie settings in staging/production. Logout and password reset revoke database session records.

Redis backing is production readiness work.