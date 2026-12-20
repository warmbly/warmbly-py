"""Logging helpers with secret redaction.

The SDK logs through a single ``warmbly`` logger and attaches a
:class:`logging.NullHandler` so that, by default, libraries stay silent and the
application controls handlers/levels (the standard-library guidance). Nothing
here calls :func:`logging.basicConfig` or sets a level.

:func:`redact` scrubs credentials before any value reaches a log record.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping

__all__ = ["RedactingLoggerAdapter", "logger", "redact", "redact_headers"]

logger = logging.getLogger("warmbly")
logger.addHandler(logging.NullHandler())

# Header names whose values must never be logged (compared case-insensitively).
_SENSITIVE_HEADERS = frozenset(
    {
        "authorization",
        "proxy-authorization",
        "x-api-key",
        "api-key",
        "x-warmbly-signature",
        "x-warmbly-token",
        "cookie",
        "set-cookie",
    }
)

# Body/query field names whose values must never be logged.
_SENSITIVE_FIELDS = frozenset(
    {
        "client_secret",
        "code",
        "code_verifier",
        "refresh_token",
        "access_token",
        "secret",
        "password",
        "two_factor_password",
        "cookies",
        "api_key",
        "signing_key",
        "auth_token",
        "webhook_url",
        "token",
        "app_password",
        "shared_password",
        "api_token",
    }
)

# Any value that looks like a prefixed Warmbly credential.
_TOKEN_RE = re.compile(r"\bwm(?:bly|agency|at|rt|ac|cid|cs)_[A-Za-z0-9_\-]+")

_REDACTED = "[redacted]"


# A credential carried in a URL query string (``?token=...``).
_QUERY_TOKEN_RE = re.compile(r"((?:^|[?&])(?:access_)?token=)[^&\s]+")


def _scrub_text(value: str) -> str:
    return _QUERY_TOKEN_RE.sub(r"\1" + _REDACTED, _TOKEN_RE.sub(_REDACTED, value))


def redact(value: object) -> object:
    """Return a copy of *value* with secrets replaced by ``[redacted]``.

    Recurses through mappings and sequences, redacting both sensitive field
    names and any string that matches a Warmbly token prefix.
    """
    if isinstance(value, str):
        return _scrub_text(value)
    if isinstance(value, Mapping):
        return {
            key: (
                _REDACTED
                if isinstance(key, str) and key.lower() in _SENSITIVE_FIELDS
                else redact(val)
            )
            for key, val in value.items()
        }
    if isinstance(value, (list, tuple)):
        scrubbed = [redact(item) for item in value]
        return type(value)(scrubbed) if isinstance(value, tuple) else scrubbed
    return value


def redact_headers(headers: Mapping[str, str]) -> dict[str, str]:
    """Return *headers* with sensitive values replaced by ``[redacted]``."""
    return {
        key: (_REDACTED if key.lower() in _SENSITIVE_HEADERS else _scrub_text(val))
        for key, val in headers.items()
    }


class RedactingLoggerAdapter(logging.LoggerAdapter):  # type: ignore[type-arg]
    """A logger for dependencies that format their own records.

    The WebSocket library logs every handshake header as ``("> %s: %s", name,
    value)`` and the request path, which can carry a credential. This adapter
    redacts the value of a sensitive header and scrubs every other argument
    (frames included, as text) before the record reaches the wrapped
    logger's handlers.
    """

    def log(self, level: int, msg: object, *args: object, **kwargs: object) -> None:
        if not self.isEnabledFor(level):
            return
        self.logger.log(level, msg, *_redact_args(args), **kwargs)


def _redact_args(args: tuple[object, ...]) -> tuple[object, ...]:
    if (
        len(args) == 2
        and isinstance(args[0], str)
        and args[0].lower() in _SENSITIVE_HEADERS
    ):
        return (args[0], _REDACTED)
    return tuple(
        a if isinstance(a, (int, float)) or a is None else _scrub_text(str(a))
        for a in args
    )
