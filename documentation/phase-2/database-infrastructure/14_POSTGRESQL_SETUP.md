# 14 PostgreSQL Setup

**Status:** BLOCKED locally; no PostgreSQL server/client was detected.

Install PostgreSQL using an official package or installer. Create `youngpreneur_ai_dev` and a dedicated application role with no superuser privileges.

PowerShell concept:
```sql
CREATE DATABASE youngpreneur_ai_dev;
CREATE ROLE youngpreneur_ai_app LOGIN PASSWORD 'replace-outside-Git';
GRANT CONNECT ON DATABASE youngpreneur_ai_dev TO youngpreneur_ai_app;
```

Set `DATABASE_URL` only in an ignored `.env` or managed secret service:
`postgresql+psycopg://USERNAME:PASSWORD@HOST:5432/youngpreneur_ai_dev`

Do not store the real password in documentation or commit it.