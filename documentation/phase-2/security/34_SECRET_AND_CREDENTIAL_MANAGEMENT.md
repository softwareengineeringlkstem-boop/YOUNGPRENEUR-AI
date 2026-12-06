# 34 Secret and Credential Management

Generate a Flask secret locally or with a secret manager. Never store real secrets in `.env.example`, frontend environment files or source.

Local: ignored `.env`.
Render: environment secret groups.
Vercel: public variables only for browser-safe values; private backend values belong on Render.

Rotation/revocation procedures exist conceptually and must be provider-specific.