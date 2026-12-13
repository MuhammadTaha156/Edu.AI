import logging

import pytest

from app.core.logging import RedactingFilter, redact
from app.utils.emailer import (
    EmailDeliveryPending,
    EmailMessage,
    LogEmailBackend,
    SmtpEmailBackend,
    build_email_backend,
)


def test_redacts_mongodb_credentials():
    text = "connect mongodb+srv://alice:s3cret@cluster0.example.mongodb.net/db?x=1 now"
    out = redact(text)
    assert "alice" not in out and "s3cret" not in out
    assert "mongodb+srv://***@cluster0.example.mongodb.net" in out


def test_redacts_bearer_tokens_and_password_pairs():
    out = redact("Authorization: Bearer abc.def-123 password=hunter2 token: zzz")
    assert "abc.def-123" not in out and "hunter2" not in out and "zzz" not in out


def test_filter_redacts_formatted_log_records(caplog):
    logger = logging.getLogger("eduai.test-redaction")
    handler = logging.StreamHandler()
    records = []
    handler.emit = records.append  # type: ignore[assignment]
    handler.addFilter(RedactingFilter())
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.info("uri is %s", "mongodb://bob:pw@host/db")
    assert records and "pw@" not in records[0].getMessage()
    logger.removeHandler(handler)


async def test_log_backend_writes_full_message_to_log(caplog, make_settings):
    caplog.set_level(logging.INFO, logger="eduai.email")
    backend = build_email_backend(make_settings())
    assert isinstance(backend, LogEmailBackend)
    await backend.send(EmailMessage(to="student@example.test", subject="Verify", body_text="Link: http://x/verify?t=abc"))
    text = caplog.text
    assert "student@example.test" in text and "Verify" in text and "http://x/verify?t=abc" in text
    assert "nothing is sent" in text


async def test_smtp_backend_is_pending_and_never_pretends_to_send(make_settings):
    backend = build_email_backend(make_settings(EMAIL_BACKEND="smtp"))
    assert isinstance(backend, SmtpEmailBackend)
    with pytest.raises(EmailDeliveryPending):
        await backend.send(EmailMessage(to="a@b.test", subject="s", body_text="b"))
