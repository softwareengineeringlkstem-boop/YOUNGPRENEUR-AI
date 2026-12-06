# 07 Session Management

Server-side session records contain opaque token hash, privacy-conscious device/browser summary, hashed IP metadata, timestamps, expiry and revocation reason. `UserSession` records are looked up using parsed UUIDs.

Absolute idle/expiry behavior is documented through 8-hour session expiry and last activity update; Redis-backed distributed propagation remains a production follow-up.