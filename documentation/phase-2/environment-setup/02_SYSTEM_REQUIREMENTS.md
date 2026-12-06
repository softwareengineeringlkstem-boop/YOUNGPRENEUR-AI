# 02 System Requirements

## Required for core local work
- Windows 10/11, Linux or macOS.
- Git 2.x.
- Node.js 20.19+ or 22.12+ for Vite 8; verified Node 24.14.0.
- npm; verified npm 11.9.0.
- Python 3.14 in current environment; Flask dependencies verified in an isolated virtual environment.
- PowerShell or equivalent shell.
- Modern browser.

## Optional services
- PostgreSQL server and `psql`/`pg_isready`.
- Redis server/managed Redis.
- Docker Desktop.
- pgAdmin or equivalent.
- GitHub CLI.

## Verification
Run `scripts/setup/verify_environment.ps1` under Windows PowerShell. It emits PASS, WARNING and FAIL without displaying secret values.

## Official downloads
Git https://git-scm.com/downloads; Node.js https://nodejs.org; Python https://python.org/downloads; PostgreSQL https://postgresql.org/download; Redis https://redis.io/downloads; Docker https://docker.com/products/docker-desktop; VS Code https://code.visualstudio.com.

## Risks
A system Python or PATH may differ from a virtual environment. Always select and verify the interpreter used for the backend.