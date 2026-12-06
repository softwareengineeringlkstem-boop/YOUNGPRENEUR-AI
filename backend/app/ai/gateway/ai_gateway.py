"""Minimal provider-independent AI gateway."""

from .base_provider import AIProviderError, AIRequest, AIResponse
from .provider_registry import ProviderRegistry


class AIGateway:
    def __init__(self, registry: ProviderRegistry | None = None):
        self.registry = registry or ProviderRegistry()

    def generate(self, provider_name: str, request: AIRequest) -> AIResponse:
        provider = self.registry.get(provider_name)
        return provider.generate(request)
