# 04 Windows Setup Guide

## Verified environment
Git 2.56.1, Node 24.14.0, npm 11.9.0 and Python 3.14.3 were detected. PostgreSQL client/server, Redis server and Docker were not detected.

## PowerShell activation
```powershell
cd backend
python -m venv .venv
Set-ExecutionPolicy -Scope Process Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Verification
```powershell
.\scripts\setup\verify_environment.ps1
```

## PostgreSQL when available
Install PostgreSQL using the official Windows installer, create `youngpreneur_ai_dev`, create an application role and set `DATABASE_URL` only in an ignored local environment or secret manager. Do not run the app as the database superuser.

## Common issues
- `npm.ps1 cannot be loaded`: invoke `npm.cmd`, configure reviewed execution policy, or use a terminal reopened after Node installation.
- Flask import resolves to another package: run from `backend` and confirm `backend/.venv/Scripts/python.exe` is used.
- Missing native PostgreSQL/Redis: follow the optional service instructions rather than claiming service availability.