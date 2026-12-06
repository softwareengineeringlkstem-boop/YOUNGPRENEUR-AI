# 20 AI Secret Management

AI credentials exist only in backend environment variables or a future secret manager. They must never enter Vite variables, HTML, JavaScript, API responses, Git or logs.

On suspected exposure: revoke/rotate the provider key, review provider usage and replace it in all environment managers. This repository contains placeholders only.