# 40 Phase 3 Troubleshooting

- `DATABASE_URL is required`: set a real PostgreSQL URL outside testing or use pytest testing mode.
- UUID/session 'None': verify `db.session.flush()` creates the UserSession before storing it in Flask session.
- Timezone comparison error: normalize naive SQLite datetimes to UTC.
- Duplicate email: use normalized email and unique constraint.
- Verification token failure: test only the latest unexpired unhashed token and ensure it is stored hashed.
- CSRF failure: fetch `/api/v1/auth/csrf` and submit `X-CSRFToken` in browser state-changing calls.
- Email not delivered: local provider is mock-only.