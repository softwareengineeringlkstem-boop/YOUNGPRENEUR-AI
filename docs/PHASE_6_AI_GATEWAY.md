# Phase 6 AI Gateway

The gateway normalizes provider text generation through `AIRequest` and `AIResponse`. ProviderRegistry contains mock, OpenAI and xAI adapters. Live providers are rejected until their key and model are configured server-side.

No live provider call is made by automated tests. Provider fallback is not silently performed by the Mentor route.