# 12 API Foundation

API prefix: `/api/v1`.

Implemented Phase 2 endpoints:
- `GET /api/v1/health`
- `GET /api/v1/health/ready`
- `GET /api/v1/system/info`

Responses are JSON. Unexpected errors return a generic code/message and server logs protected diagnostics. `404`, `405` and `429` use stable public error codes. Correlation-ID middleware and pagination conventions are future implementation items.

No authentication or future business API is claimed.