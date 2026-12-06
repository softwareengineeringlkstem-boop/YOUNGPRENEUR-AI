# 38 Automated Testing Guide

Backend:
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest tests -q
.\.venv\Scripts\python.exe -m pip check
```

Frontend:
```powershell
cd ..
npm ci
npm run build
```

CI runs both builds/tests through `.github/workflows/ci.yml`. No live AI or payment call is part of automated tests.