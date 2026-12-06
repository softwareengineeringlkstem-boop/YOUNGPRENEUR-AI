"""xAI/Grok OpenAI-compatible adapter."""

from ..gateway.base_provider import AIRequest, AIResponse, AIProviderError, BaseAIProvider


class XAIProvider(BaseAIProvider):
    def __init__(self, api_key: str = "", model: str = "", timeout_seconds: float = 30.0):
        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds

    @property
    def name(self) -> str:
        return "xai"

    @property
    def capabilities(self) -> dict[str, bool]:
        return {"text": True, "streaming": True, "structured_output": True}

    def is_configured(self) -> bool:
        return bool(self.api_key and self.model)

    def generate(self, request: AIRequest) -> AIResponse:
        if not self.is_configured():
            raise AIProviderError("xAI provider is not configured")
        try:
            from openai import OpenAI
            client = OpenAI(api_key=self.api_key, base_url="https://api.x.ai/v1", timeout=request.timeout_seconds or self.timeout_seconds)
            messages = []
            if request.system_prompt:
                messages.append({"role": "system", "content": request.system_prompt})
            messages.extend({"role": item["role"], "content": item["content"]} for item in request.history)
            messages.append({"role": "user", "content": request.prompt})
            result = client.chat.completions.create(model=request.model or self.model, messages=messages)
            text = result.choices[0].message.content or ""
            usage = {
                "input_tokens": getattr(result.usage, "prompt_tokens", 0) if result.usage else 0,
                "output_tokens": getattr(result.usage, "completion_tokens", 0) if result.usage else 0,
                "total_tokens": getattr(result.usage, "total_tokens", 0) if result.usage else 0,
            }
            return AIResponse(text=text, model=request.model or self.model, provider=self.name, usage=usage)
        except AIProviderError:
            raise
        except Exception as error:
            raise AIProviderError(f"xAI request failed: {type(error).__name__}") from error
