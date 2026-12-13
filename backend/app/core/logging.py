"""Logging setup with secret redaction.

A filter removes credentials from every log line before it is written:
- user:password in MongoDB connection strings
- Bearer tokens
- password=... style pairs
Application code must still avoid logging secrets in the first place.
"""
from __future__ import annotations

import logging
import re
import sys

_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"(mongodb(?:\+srv)?://)[^@\s/]+@", re.IGNORECASE), r"\1***@"),
    (re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/=]+", re.IGNORECASE), r"\1***"),
    (re.compile(r"((?:password|passwd|secret|token|api[_-]?key)\s*[=:]\s*)[^\s,;&\"']+", re.IGNORECASE), r"\1***"),
]


def redact(text: str) -> str:
    for pattern, replacement in _PATTERNS:
        text = pattern.sub(replacement, text)
    return text


#: The development email log writes verification and reset LINKS on purpose, so a developer can open them while no
#: email provider exists. Only this logger is exempt. Settings refuse the log email backend in production, and
#: passwords and JWTs are never put in these messages.
UNREDACTED_LOGGERS = frozenset({"eduai.email"})


class RedactingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if record.name in UNREDACTED_LOGGERS:
            return True
        try:
            message = record.getMessage()
        except Exception:  # noqa: BLE001 - never break logging
            return True
        redacted = redact(message)
        if redacted != message:
            record.msg = redacted
            record.args = ()
        return True


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    handler.addFilter(RedactingFilter())

    root = logging.getLogger()
    for existing in list(root.handlers):
        if getattr(existing, "_eduai", False):
            root.removeHandler(existing)
    handler._eduai = True  # type: ignore[attr-defined]
    root.addHandler(handler)
    root.setLevel(level)
