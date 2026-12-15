"""Property-based tests for settings invariants."""

from hypothesis import given
from hypothesis import strategies as st
from pydantic import ValidationError
import pytest

from ekko.config.settings import ServerSettings

_MIN_PORT = 1
_MAX_PORT = 65535


@pytest.mark.unit
@given(port=st.integers(min_value=_MIN_PORT, max_value=_MAX_PORT))
def test_in_range_port_is_accepted(port: int) -> None:
    """Accept every TCP port in the valid range."""
    assert ServerSettings(port=port).port == port


@pytest.mark.unit
@given(
    port=st.one_of(
        st.integers(max_value=_MIN_PORT - 1), st.integers(min_value=_MAX_PORT + 1)
    )
)
def test_out_of_range_port_is_rejected(port: int) -> None:
    """Reject ports outside the valid TCP range."""
    with pytest.raises(ValidationError):
        ServerSettings(port=port)
