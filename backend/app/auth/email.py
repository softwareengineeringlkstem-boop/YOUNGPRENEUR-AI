"""Development-safe email provider abstraction."""
import smtplib
import ssl
from abc import ABC, abstractmethod
from email.message import EmailMessage

from flask import current_app

class EmailProvider(ABC):
    @abstractmethod
    def send(self, recipient: str, subject: str, body: str, html: str | None = None) -> dict:
        raise NotImplementedError


class ConsoleEmailProvider(EmailProvider):
    """Generates a local message only; it never claims external delivery."""

    def send(self, recipient: str, subject: str, body: str, html: str | None = None) -> dict:
        return {"status": "mock-generated", "recipient": recipient, "subject": subject}




class AppEmailProvider(EmailProvider):
    """Send through SMTP when configured; in development, log the message instead."""

    def send(self, recipient: str, subject: str, body: str, html: str | None = None) -> dict:
        config = current_app.config
        if not config["SMTP_HOST"]:
            if config["APP_ENV"] == "development":
                current_app.logger.warning("DEV EMAIL to %s: %s\n%s", recipient, subject, body)
            else:
                current_app.logger.error("SMTP_HOST is not set; email was not sent")
            return {"status": "not-sent"}
        message = EmailMessage()
        message["From"] = config["MAIL_FROM"] or config["SMTP_USERNAME"]
        message["To"] = recipient
        message["Subject"] = subject
        message.set_content(body)

        if html:
            message.add_alternative(html, subtype="html")

        try:
            with smtplib.SMTP(config["SMTP_HOST"], config["SMTP_PORT"], timeout=10) as smtp:
                smtp.starttls(context=ssl.create_default_context())
                smtp.login(config["SMTP_USERNAME"], config["SMTP_PASSWORD"])
                smtp.send_message(message)
        except (smtplib.SMTPException, OSError):
            current_app.logger.exception("Email delivery failed")
            return {"status": "failed"}
        return {"status": "sent"}
