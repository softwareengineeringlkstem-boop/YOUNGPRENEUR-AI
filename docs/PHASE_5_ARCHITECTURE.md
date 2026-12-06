# Phase 5 Architecture

## Application shell
The authenticated shell is `frontend/app/index.html`. It includes a responsive sidebar, top context controls, real dashboard APIs, five future-pillar cards and an honest unavailable-data state.

## Shared utilities
- `frontend/shared/js/api.js`: credentials, timeout, normalized errors.
- `frontend/shared/js/theme.js`: system/dark/light themes and safe local fallback.
- `frontend/app/*`: dashboard, notifications, search, settings and module states.

## Backend
Dashboard, notification and search Blueprints use existing session decorators and tenant membership records. No frontend role or permission controls are authoritative.

## Context
Active organization/business IDs are stored in the server session and revalidated against membership. Dashboard overview returns names only when the server finds authorized membership.