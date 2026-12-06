# 08 Logout and Device Sessions

Endpoints:
- `POST /auth/logout`
- `GET /auth/sessions`
- `DELETE /auth/sessions/<session_id>`
- `POST /auth/logout-all`

Only sessions owned by the authenticated user may be listed/revoked. Logout clears browser state after recording revocation.