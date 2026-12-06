# 08 Frontend Environment Configuration

`frontend/.env.example` contains only public variables:
- `VITE_API_BASE_URL`
- `VITE_APP_NAME`
- `VITE_APP_ENV`

Only `VITE_*` values are browser-safe. Provider credentials, database URLs and Flask secrets must remain outside frontend environment files.

Production API URLs must be explicit after the backend is deployed. Do not use frontend variables to authenticate a provider or database.