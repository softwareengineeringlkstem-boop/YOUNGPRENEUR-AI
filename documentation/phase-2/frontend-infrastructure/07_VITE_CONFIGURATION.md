# 07 Vite Configuration

Vite 8.4.1 is configured as an HTML multi-page build. `frontend/vite.config.js` defines the landing page and five static prototype pages, localhost development/preview hosts and an `/api` proxy to `127.0.0.1:5000`.

Commands:
- `npm --workspace frontend run dev`
- `npm --workspace frontend run build`
- `npm --workspace frontend run preview`

The build output is `frontend/dist`. SPA fallback is unnecessary unless client-side routing is introduced later.

Status: PASS for build configuration. Development server and HTTP preview should be rerun after source changes.