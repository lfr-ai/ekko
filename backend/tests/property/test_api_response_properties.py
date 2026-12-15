"""Property-based invariants for API response schemas."""

from hypothesis import given, settings
from hypothesis import strategies as st
from pydantic import ValidationError
import pytest

from ekko.presentation.api.enums import StreamStatus
from ekko.presentation.api.schemas.responses import (
    HealthDetails,
    HealthResponse,
    StreamResponse,
)

pytestmark = pytest.mark.property


@settings(max_examples=50)
@given(ok=st.booleans(), sys_listening=st.booleans(), mic_listening=st.booleans())
def test_health_response_when_constructed_then_json_roundtrip_is_lossless(
    ok: bool, sys_listening: bool, mic_listening: bool
) -> None:
    """HealthResponse should survive a JSON round-trip unchanged."""
    response = HealthResponse(
        ok=ok,
        details=HealthDetails(
            sys_server_listening=sys_listening, mic_server_listening=mic_listening
        ),
    )

    assert HealthResponse.model_validate_json(response.model_dump_json()) == response


@given(status=st.text(min_size=1, max_size=20))
def test_stream_response_when_status_unknown_then_rejected(status: str) -> None:
    """StreamResponse should only accept declared stream states."""
    payload = {"status": status}
    if status in StreamStatus:
        assert StreamResponse.model_validate(payload).status == status
        return
    with pytest.raises(ValidationError):
        StreamResponse.model_validate(payload)
