# 06 Dependency Management

## Frontend
`package.json` declares scripts and Vite; `package-lock.json` provides npm reproducibility. Update deliberately and test `npm ci && npm run build`.

## Backend
`backend/requirements.txt` contains the isolated environment freeze. Upgrade package groups, run `pip check` and pytest, then review security advisories.

Commands:
```powershell
cd backend
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pip install --upgrade <package>
.\.venv\Scripts\python.exe -m pip freeze > requirements.txt
```

Do not add packages without a current architectural need. Python `pip-audit` and npm audit are later/optional security checks, not proof of secure code.