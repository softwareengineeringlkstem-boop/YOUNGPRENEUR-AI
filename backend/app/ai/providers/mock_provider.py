"""Deterministic offline provider used for tests and local development."""

from ..gateway.base_provider import AIProviderError, AIRequest, AIResponse, BaseAIProvider


class MockAIProvider(BaseAIProvider):
    @property
    def name(self) -> str:
        return "mock"

    @property
    def capabilities(self) -> dict[str, bool]:
        return {"text": True, "streaming": True, "structured_output": False}

    def is_configured(self) -> bool:
        return True

    def generate(self, request: AIRequest) -> AIResponse:
        if not request.prompt.strip():
            raise AIProviderError("Prompt cannot be empty")
        return AIResponse(
            text="Mock provider response; no external AI request was made.",
            model=request.model or "mock-model",
            provider=self.name,
            usage={"input_tokens": 0, "output_tokens": 0},
        )
