"""Correlation identifiers bound to the current request's execution context.

A ``contextvars.ContextVar`` carries the request id across the async call stack
so log records are enriched with it without threading it through signatures.
Inbound ids are validated before they are echoed or logged.
"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
import re
from typing import TYPE_CHECKING, Final
from uuid import uuid4

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

MAX_REQUEST_ID_LENGTH: Final[int] = 128

# Visible ASCII safe in headers and log lines: no spaces, quotes or separators.
_REQUEST_ID_PATTERN = re.compile(
    rf"[A-Za-z0-9._:+/=-]{{1,{MAX_REQUEST_ID_LENGTH}}}", re.ASCII
)
# Danish CPR shape (DDMMYY-XXXX or DDMMYYXXXX); such ids are never echoed.
_CPR_SHAPE = re.compile(r"(?<!\d)\d{6}-?\d{4}(?!\d)")
_REQUEST_ID = ContextVar[str | None]("ekko_request_id", default=None)


def is_request_id(value: str) -> bool:
    """Check whether ``value`` is safe to echo in a header and write to logs."""
    if _CPR_SHAPE.search(value):
        return False
    return _REQUEST_ID_PATTERN.fullmatch(value) is not None


def resolve_request_id(*, values: Sequence[str]) -> str:
    """Keep a single well-formed inbound id, otherwise generate a UUID4.

    Missing, repeated, oversized, malformed, or CPR-bearing values are replaced,
    never echoed.

    Args:
        values (Sequence[str]): Every inbound ``X-Request-ID`` header value.

    Returns:
        str: The request id to bind for the request.
    """
    if len(values) == 1 and is_request_id(values[0]):
        return values[0]
    return str(uuid4())


def current_request_id() -> str | None:
    """Get the id bound to the running request, or ``None`` outside a request."""
    return _REQUEST_ID.get()


@contextmanager
def bound_request_id(*, request_id: str) -> Iterator[None]:
    """Bind ``request_id`` for the enclosed block and restore the prior value."""
    token = _REQUEST_ID.set(request_id)
    try:
        yield
    finally:
        _REQUEST_ID.reset(token)
