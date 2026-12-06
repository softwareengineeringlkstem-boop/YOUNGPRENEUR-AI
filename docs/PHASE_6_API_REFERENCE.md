# Phase 6 API Reference

- `GET /api/v1/ai/mentor/status`
- `GET /api/v1/ai/mentor/modes`
- `GET /api/v1/ai/mentor/suggestions`
- `GET/POST/PATCH/DELETE /api/v1/ai/conversations[/<id>]`
- `POST /api/v1/ai/conversations/<id>/messages`
- `GET/PATCH /api/v1/ai/preferences`
- `GET /api/v1/ai/usage`
- `POST /api/v1/ai/feedback`

All routes require authentication. Missing/unauthorized conversation IDs return 404.