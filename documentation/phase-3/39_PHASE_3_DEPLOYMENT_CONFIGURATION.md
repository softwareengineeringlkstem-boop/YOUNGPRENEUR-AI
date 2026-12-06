# 39 Phase 3 Deployment Configuration

Development session cookies are HTTP-only. Staging/production configure Secure cookies and strict SSL CSRF. Production requires `SECRET_KEY`, PostgreSQL `DATABASE_URL`, HTTPS, correct CORS and a persistent session/rate store.

No deployment was attempted.