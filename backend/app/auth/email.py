"""Development-safe email provider abstraction."""

from abc import ABC, abstractmethod


class EmailProvider(ABC):
    @abstractmethod
    def send(self, recipient: str, subject: str, body: str) -> dict:
        raise NotImplementedError


class ConsoleEmailProvider(EmailProvider):
    """Generates a local message only; it never claims external delivery."""

    def send(self, recipient: str, subject: str, body: str) -> dict:
        return {"status": "mock-generated", "recipient": recipient, "subject": subject}
