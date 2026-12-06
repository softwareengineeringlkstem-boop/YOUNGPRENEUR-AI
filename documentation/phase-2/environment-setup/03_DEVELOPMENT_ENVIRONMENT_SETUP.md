# 03 Development Environment Setup

## Repository setup
Clone or open the workspace, initialize Git if absent, and use separate branches only after repository ownership is established.

## Frontend
```powershell
cd frontend
npm install
npm run dev
npm run build
```

## Backend
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
python -m pytest backend\tests -q
cd backend
python -m flask --app run db upgrade
python run.py
```

Linux/macOS:
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
python -m pytest backend/tests -q
cd backend
python -m flask --app run db upgrade
python run.py
```

## Configuration
Local development uses an ignored SQLite database if `DATABASE_URL` is not set. A repository-root `.env` is loaded regardless of the directory used to start the backend. Set `DATABASE_URL` there to use a local PostgreSQL database instead. Staging and production require an explicit `DATABASE_URL` and `SECRET_KEY`. Never copy real secrets into frontend files or Git.

## Verification
Run `scripts/setup/verify_environment.ps1` and inspect PASS/WARNING/FAIL, not only exit status.

## Troubleshooting
An execution-policy error requires either a reviewed local policy or `-ExecutionPolicy Bypass -File` for the verification script.