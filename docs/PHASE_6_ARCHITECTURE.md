# Phase 6 Architecture

## Components
- Provider-independent gateway and adapters.
- OpenAI and xAI-compatible server-side adapters.
- Mock provider for tests/local fallback.
- Central orchestrator and normalized provider errors.
- Mentor prompt modes and response safety guards.
- Private AI conversations, messages, usage, feedback and preferences.
- Knowledge metadata and low-cost title search abstraction.

## Trust boundaries
The browser cannot hold provider credentials or permissions. Every chat request validates the server session, conversation ownership and prompt safety. Organization/business context is stored only in conversation metadata and is not exposed automatically to AI requests.