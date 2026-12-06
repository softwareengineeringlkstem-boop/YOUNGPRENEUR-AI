# 13 Backend Dependencies

Backend dependencies are pinned in `backend/requirements.txt`. Core packages include Flask, SQLAlchemy, Flask-SQLAlchemy, Flask-Migrate, Pydantic, psycopg, Flask-CORS, Flask-Limiter, Celery, Redis, Gunicorn and pytest.

Install from the backend directory:
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

The isolated virtual environment passed `pip check`. Dependency freeze updates should be reviewed for compatibility and advisories.