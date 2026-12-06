# 13 User Profile API

- `GET /api/v1/users/me`
- `PATCH /api/v1/users/me`
- `GET/PATCH /api/v1/users/me/preferences`
- `POST /api/v1/account/deletion-request`
- `GET /api/v1/account/deletion-request`

Profile PATCH rejects protected fields by code and updates only an allowlist. Another user's profile cannot be addressed through browser identity.