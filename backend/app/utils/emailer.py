"""Pluggable email delivery (decision D-02: provider pending).

Backends, chosen by the EMAIL_BACKEND setting:
- "log":  writes the whole message, including any link, to the server log.
          Development only. Settings refuse this backend when APP_ENV=production,
          because links in logs would expose one-time tokens.
- "smtp": reserved for the provider chosen under D-02. Not implemented yet.
          Sending raises EmailDeliveryPending so nothing is silently dropped.

No provider-specific code lives here. Callers depend only on EmailBackend.send().
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.core.config import Settings

logger = logging.getLogger("eduai.email")


class EmailDeliveryPending(RuntimeError):
    """Raised when real email delivery is requested but no provider has been chosen (D-02)."""


@dataclass(frozen=True)
class EmailMessage:
    to: str
    subject: str
    body_text: str
    sender: str | None = None


class EmailBackend(ABC):
    #: "log_only": messages are only written to the server log (development). "smtp": really delivered.
    #: API responses report this so nothing claims an email was delivered when it was not.
    mode: str = "log_only"

    @abstractmethod
    async def send(self, message: EmailMessage) -> None:
        """Deliver one message or raise."""


class LogEmailBackend(EmailBackend):
    def __init__(self, default_sender: str) -> None:
        self._default_sender = default_sender

    async def send(self, message: EmailMessage) -> None:
        logger.info(
            "EMAIL (log backend, nothing is sent)\n  from: %s\n  to: %s\n  subject: %s\n  ----\n%s\n  ----",
            message.sender or self._default_sender,
            message.to,
            message.subject,
            message.body_text,
        )


class SmtpEmailBackend(EmailBackend):
    mode = "smtp"

    async def send(self, message: EmailMessage) -> None:
        raise EmailDeliveryPending(
            "EMAIL_BACKEND=smtp is not implemented yet: the email provider (decision D-02) has not been chosen."
        )


def build_email_backend(settings: Settings) -> EmailBackend:
    if settings.email_backend == "smtp":
        return SmtpEmailBackend()
    return LogEmailBackend(default_sender=settings.email_from)
