# 29 Vercel Frontend Deployment

`vercel.json` selects root build command `npm --prefix frontend run build` and output `frontend/dist`. Vite uses multi-page HTML inputs.

Set public `VITE_API_BASE_URL` in Vercel. Never add provider keys or backend secrets as Vite variables.

Verified locally: Vite build succeeds. Verified remotely: BLOCKED, no Vercel project/account.