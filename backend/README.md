# Backend

The Flask API, SQLAlchemy models, migrations, authentication, and backend tests live here. PostgreSQL is intended for deployed environments. Local development uses SQLite automatically when `DATABASE_URL` is unset.

## Local development

From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
cd backend
python -m flask --app run db upgrade
python run.py
```

The local SQLite database is created under `backend\instance\youngpreneur-ai-dev.sqlite3`. To use PostgreSQL locally, set `DATABASE_URL` in the repository-root `.env` file before starting the API.

For production or staging, configure `APP_ENV`, `SECRET_KEY`, and `DATABASE_URL`; the application does not fall back to SQLite in those environments.

## Tests

From the repository root:

```powershell
python -m pytest backend\tests -q
```

Do not put production credentials or data in local development or commit `.env` files.