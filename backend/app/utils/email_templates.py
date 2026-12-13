"""Plain-text email bodies for authentication. Links point at the frontend (FRONTEND_URL).

The links contain one-time tokens. The log email backend writes them to the server log in development only;
settings refuse that backend in production.
"""
from __future__ import annotations

from urllib.parse import quote

from app.utils.emailer import EmailMessage


def _link(frontend_url: str, path: str, token: str) -> str:
    return f"{frontend_url.rstrip('/')}{path}?token={quote(token, safe='')}"


def verification_email(*, to: str, full_name: str, frontend_url: str, token: str, hours: int) -> EmailMessage:
    return EmailMessage(
        to=to,
        subject="Verify your Edu.AI account",
        body_text=(
            f"Hello {full_name},\n\n"
            "Someone registered an Edu.AI student account with this email address. If that was you, open the link "
            f"below and enter the password you chose to activate the account. The link works once and expires in {hours} hours.\n\n"
            f"{_link(frontend_url, '/verify-email', token)}\n\n"
            "If you did not register, ignore this message. No account will be activated.\n"
        ),
    )


def password_reset_email(*, to: str, full_name: str, frontend_url: str, token: str, minutes: int) -> EmailMessage:
    return EmailMessage(
        to=to,
        subject="Reset your Edu.AI password",
        body_text=(
            f"Hello {full_name},\n\n"
            f"Use the link below to choose a new password. It works once and expires in {minutes} minutes.\n\n"
            f"{_link(frontend_url, '/reset-password', token)}\n\n"
            "If you did not ask for this, ignore this message. Your password has not changed.\n"
        ),
    )
