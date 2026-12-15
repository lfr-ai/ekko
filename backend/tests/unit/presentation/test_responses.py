"""Unit tests for API error response builders."""

from __future__ import annotations

from fastapi import FastAPI, status
import pytest

from ekko.presentation.api.enums import StandardErrorDetail
from ekko.presentation.api.responses import (
    GLOBAL_ERROR_RESPONSES,
    api_error,
    error_responses,
)


def _documented_examples(*errors: StandardErrorDetail, status_code: int) -> list[str]:
    """Collect the OpenAPI example names documented for one route status, in order."""
    app = FastAPI(responses=GLOBAL_ERROR_RESPONSES)

    @app.get("/test", responses=error_responses(*errors))
    async def _endpoint() -> None:
        return None

    route_responses = app.openapi()["paths"]["/test"]["get"]["responses"]
    return list(
        route_responses[str(status_code)]["content"]["application/json"]["examples"]
    )


@pytest.mark.unit
class TestErrorResponses:
    """Test OpenAPI error response grouping."""

    def test_groups_errors_by_status(self) -> None:
        """Errors sharing a status become examples of one response."""
        examples = _documented_examples(
            StandardErrorDetail.STREAM_CONTROLLER_UNAVAILABLE,
            StandardErrorDetail.AUDIO_DEVICE_UNAVAILABLE,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

        assert examples == ["STREAM_CONTROLLER_UNAVAILABLE", "AUDIO_DEVICE_UNAVAILABLE"]

    def test_keeps_global_error_sharing_the_status(self) -> None:
        """A route-level 422 still documents the app-wide validation error first."""
        examples = _documented_examples(
            StandardErrorDetail.REQUEST_NOT_PROCESSABLE,
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )

        assert examples == ["REQUEST_VALIDATION_FAILURE", "REQUEST_NOT_PROCESSABLE"]

    def test_documents_global_errors_on_every_route(self) -> None:
        """Routes without their own errors still document the app-wide 500."""
        examples = _documented_examples(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

        assert examples == ["INTERNAL_ERROR", "RESPONSE_VALIDATION_FAILURE"]

    def test_documents_plain_text_body_limit_response(self) -> None:
        """The app-wide 413 also documents the middleware's plain-text body."""
        content = GLOBAL_ERROR_RESPONSES[status.HTTP_413_CONTENT_TOO_LARGE]["content"]

        assert content["text/plain"]["example"] == "Content Too Large"


@pytest.mark.unit
class TestAPIError:
    """Test HTTP exceptions built from standard error details."""

    def test_uses_mapped_status_and_detail(self) -> None:
        """The exception carries the detail's mapped status and text."""
        exc = api_error(StandardErrorDetail.STREAM_CONTROLLER_UNAVAILABLE)

        assert exc.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
        assert exc.detail == "Stream controller unavailable"
