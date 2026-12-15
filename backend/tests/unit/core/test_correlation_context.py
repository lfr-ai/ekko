"""Tests for request-id validation and context binding."""

from __future__ import annotations

import pytest

from ekko.core.correlation_context import (
    MAX_REQUEST_ID_LENGTH,
    bound_request_id,
    current_request_id,
    is_request_id,
    resolve_request_id,
)

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    "value", ["abc", "a.b_c:d+e/f=g-h", "x" * MAX_REQUEST_ID_LENGTH]
)
def test_is_request_id_accepts_header_safe_ascii(value: str) -> None:
    """Accept visible header-safe ASCII up to the length limit."""
    assert is_request_id(value)


@pytest.mark.parametrize(
    "value",
    [
        "",
        "x" * (MAX_REQUEST_ID_LENGTH + 1),
        "has space",
        'quote"',
        "æøå",
        "0101901234",
        "req-010190-1234",
    ],
)
def test_is_request_id_rejects_unsafe_values(value: str) -> None:
    """Reject empty, oversized, non-ASCII, separator, and CPR-shaped values."""
    assert not is_request_id(value)


def test_resolve_request_id_rejects_repeated_headers() -> None:
    """Replace ambiguous duplicate headers with a fresh id."""
    resolved = resolve_request_id(values=["a", "a"])

    assert resolved != "a"
    assert is_request_id(resolved)


def test_bound_request_id_restores_previous_value() -> None:
    """Restore the outer binding when the block exits."""
    assert current_request_id() is None
    with bound_request_id(request_id="outer"):
        with bound_request_id(request_id="inner"):
            assert current_request_id() == "inner"
        assert current_request_id() == "outer"
    assert current_request_id() is None
