"""Provider-independent AI provider contract."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Iterator


@dataclass(frozen=True)
class AIRequest:
    prompt: str
    model: str
    timeout_seconds: float = 30.0
    system_prompt: str = ""
    history: tuple[dict[str, str], ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class AIResponse:
    text: str
    model: str
    provider: str
    usage: dict[str, Any]


class AIProviderError(Exception):
    """Normalized provider failure."""


class BaseAIProvider(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        raise NotImplementedError

    @property
    @abstractmethod
    def capabilities(self) -> dict[str, bool]:
        raise NotImplementedError

    @abstractmethod
    def generate(self, request: AIRequest) -> AIResponse:
        raise NotImplementedError

    def stream(self, request: AIRequest) -> Iterator[str]:
        yield self.generate(request).text

    @abstractmethod
    def is_configured(self) -> bool:
        raise NotImplementedError
