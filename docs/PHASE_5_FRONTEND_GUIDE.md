# Phase 5 Frontend Guide

Run `npm install` and `npm run dev` from the repository root. The authenticated dashboard is at `frontend/app/index.html`; Vite serves it through the multi-page build.

All app HTML files use inline page CSS and module scripts. Shared API/theme utilities remain separate JavaScript modules.

The dashboard requires an authenticated Flask session and calls `/api/v1/dashboard/overview`, `/api/v1/dashboard/getting-started`, `/api/v1/dashboard/activity`, `/api/v1/user/businesses` and `/api/v1/user/active-context`.