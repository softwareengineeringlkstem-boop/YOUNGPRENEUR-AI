# 16 SQLAlchemy and Migrations

Flask-Migrate/Alembic is initialized. Migration commands:
```powershell
cd backend
.\.venv\Scripts\python.exe -m flask --app run.py db current
.\.venv\Scripts\python.exe -m flask --app run.py db migrate -m "describe change"
.\.venv\Scripts\python.exe -m flask --app run.py db upgrade
.\.venv\Scripts\python.exe -m flask --app run.py db downgrade <revision>
```

No product migration is added by this phase. `db current` cannot be evidence of a PostgreSQL migration until PostgreSQL is connected. Never run destructive migration commands against unknown databases.