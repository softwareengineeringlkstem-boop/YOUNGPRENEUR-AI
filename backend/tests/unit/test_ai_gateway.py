from app.ai.gateway.ai_gateway import AIGateway
from app.ai.gateway.base_provider import AIProviderError, AIRequest
from app.ai.gateway.provider_registry import ProviderRegistry
from app.ai.providers.mock_provider import MockAIProvider


def test_mock_provider_returns_safe_response():
    gateway = AIGateway(ProviderRegistry())
    response = gateway.generate("mock", AIRequest(prompt="Hello", model="mock-model"))

    assert response.provider == "mock"
    assert "Mock provider response" in response.text


def test_missing_provider_is_normalized():
    gateway = AIGateway(ProviderRegistry())

    try:
        gateway.generate("missing", AIRequest(prompt="Hello", model="unused"))
    except AIProviderError as error:
        assert str(error) == "Unknown AI provider"
    else:
        raise AssertionError("Unknown provider unexpectedly succeeded")


def test_empty_prompt_is_rejected():
    provider = MockAIProvider()

    try:
        provider.generate(AIRequest(prompt="  ", model="mock-model"))
    except AIProviderError:
        return
    raise AssertionError("Empty prompt unexpectedly succeeded")
