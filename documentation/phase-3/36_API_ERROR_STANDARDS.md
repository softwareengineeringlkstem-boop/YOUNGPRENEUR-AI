# 36 API Error Standards

Errors use `error.code`, `error.message` and optional safe `fields`. Login failures use generic credential messages. Unknown-account and duplicate-registration responses avoid account enumeration. Public verification/reset responses remain generic where appropriate.