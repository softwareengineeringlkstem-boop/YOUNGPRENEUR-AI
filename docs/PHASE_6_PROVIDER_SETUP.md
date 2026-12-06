# Phase 6 Provider Setup

Set server-side environment variables:

```text
OPENAI_API_KEY=
OPENAI_MODEL=
XAI_API_KEY=
XAI_MODEL=
AI_DEFAULT_PROVIDER=mock
AI_FALLBACK_ENABLED=false
AI_ENABLE_STREAMING=false
AI_REQUEST_TIMEOUT_SECONDS=30
AI_MAX_INPUT_TOKENS=
AI_MAX_OUTPUT_TOKENS=
```

Do not use `VITE_` variables for secrets. OpenAI and xAI model names must be verified with current provider documentation. No live provider credential has been supplied in this workspace.