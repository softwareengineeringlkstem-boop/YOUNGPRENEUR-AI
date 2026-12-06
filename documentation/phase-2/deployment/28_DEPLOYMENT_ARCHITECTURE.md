# 28 Deployment Architecture

Target: Vercel frontend, Render web service and worker, managed PostgreSQL, optional Redis, private object storage and centralized logs. No account or paid service is configured.

Deployments must separate frontend/backend/database/secrets between staging and production. Vercel/Render URLs and managed database SSL settings require approved provider configuration.