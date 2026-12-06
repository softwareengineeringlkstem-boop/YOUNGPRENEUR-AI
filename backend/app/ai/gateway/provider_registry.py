"""Provider registration and resolution; no external credentials are required."""

import os

from .base_provider import AIProviderError, BaseAIProvider
from ..providers.mock_provider import MockAIProvider
from ..providers.openai_provider import OpenAIProvider
from ..providers.xai_provider import XAIProvider


class ProviderRegistry:
    def __init__(self):
        self._providers: dict[str, BaseAIProvider] = {
            "mock": MockAIProvider(),
            "openai": OpenAIProvider(os.getenv("OPENAI_API_KEY", ""), os.getenv("OPENAI_MODEL", "")),
            "xai": XAIProvider(os.getenv("XAI_API_KEY", ""), os.getenv("XAI_MODEL", "")),
        }

    def register(self, provider: BaseAIProvider) -> None:
        self._providers[provider.name] = provider

    def get(self, name: str) -> BaseAIProvider:
        provider = self._providers.get(name)
        if provider is None:
            raise AIProviderError("Unknown AI provider")
        if not provider.is_configured():
            raise AIProviderError("AI provider is not configured")
        return provider
