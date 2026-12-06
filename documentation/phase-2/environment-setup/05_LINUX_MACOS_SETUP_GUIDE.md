# 05 Linux and macOS Setup Guide

## Frontend
```bash
cd frontend
npm install
npm run dev
npm run build
```

## Backend
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest tests -q
python run.py
```

## PostgreSQL
Install through the platform package manager or official installer. Create a dedicated database/user and set `DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/youngpreneur_ai_dev` in ignored local configuration.

## Redis
Optional native service or Docker. Configure `REDIS_URL`, `CELERY_BROKER_URL` and `CELERY_RESULT_BACKEND` only after a broker is available.

## Verification
Use `python` and shell commands to check versions. The PowerShell verifier is Windows-oriented; add a POSIX verifier in a later infrastructure task if required.