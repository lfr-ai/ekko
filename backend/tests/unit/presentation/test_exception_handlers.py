"""Unit tests for FastAPI exception handlers."""

from __future__ import annotations

import logging

from fastapi import FastAPI, status
from fastapi.testclient import TestClient
from pydantic import BaseModel
import pytest

from ekko.core.exceptions import (
    AudioDeviceError,
    ConfigurationError,
    EkkoError,
    LLMError,
    PromptError,
    STTError,
)
from ekko.presentation.api.enums import StandardErrorDetail
from ekko.presentation.api.exception_handlers import register_exception_handlers
from ekko.presentation.api.responses import api_error

_HANDLERS_LOGGER = "ekko.presentation.api.exception_handlers"


class _Body(BaseModel):
    """Validated body with one integer field."""

    value: int


@pytest.fixture
def app() -> FastAPI:
    """Create test FastAPI app with exception handlers registered."""
    app = FastAPI()
    register_exception_handlers(app)
    return app


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    """Create test client."""
    return TestClient(app, raise_server_exceptions=False)


@pytest.mark.unit
class TestRequestValidationError:
    """Test RequestValidationError handler."""

    def test_validation_error_maps_to_unprocessable_entity(
        self, app: FastAPI, client: TestClient
    ) -> None:
        """Validation errors produce HTTP 422."""

        @app.post("/test")
        async def _endpoint(body: _Body) -> dict[str, object]:
            _ = body
            return {}

        response = client.post("/test", json={"value": "not_int"})
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
        assert response.json()["detail"] == "Request validation error"

    def test_logs_field_location_without_input(
        self, app: FastAPI, client: TestClient, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Validation failures log field locations and types, never input values."""

        @app.post("/test")
        async def _endpoint(body: _Body) -> dict[str, object]:
            _ = body
            return {}

        with caplog.at_level(logging.WARNING, logger=_HANDLERS_LOGGER):
            client.post("/test", json={"value": "010190-1234"})

        record = caplog.records[-1]
        assert record.exc_info is None
        assert record.__dict__["validation_errors"] == ["body.value:int_parsing"]
        assert record.__dict__["http_status"] == 422
        assert record.__dict__["error_type"] == "RequestValidationError"
        assert "path" not in record.__dict__
        assert "010190-1234" not in caplog.text


@pytest.mark.unit
class TestHTTPException:
    """Test HTTPException handler."""

    def test_passes_detail_through_and_logs(
        self, app: FastAPI, client: TestClient, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Route-raised HTTP exceptions keep their detail and are logged."""

        @app.get("/test")
        async def _endpoint() -> None:
            raise api_error(StandardErrorDetail.STREAM_CONTROLLER_UNAVAILABLE)

        with caplog.at_level(logging.WARNING, logger=_HANDLERS_LOGGER):
            response = client.get("/test")

        assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
        assert response.json() == {"detail": "Stream controller unavailable"}
        assert caplog.records[-1].levelno == logging.ERROR


@pytest.mark.unit
class TestConfigurationError:
    """Test ConfigurationError handler."""

    def test_returns_500_with_masked_message(
        self, app: FastAPI, client: TestClient
    ) -> None:
        """Configuration errors produce masked HTTP 500 responses."""

        @app.get("/test")
        async def _endpoint() -> None:
            msg = "Missing EKKO_CHAT__OPENAI_API_KEY"
            raise ConfigurationError(msg)

        response = client.get("/test")
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert response.json()["detail"] == "Configuration error"


@pytest.mark.unit
class TestAudioDeviceError:
    """Test AudioDeviceError handler."""

    def test_audio_device_error_maps_to_service_unavailable(
        self, app: FastAPI, client: TestClient
    ) -> None:
        """Audio device failures produce HTTP 503."""

        @app.get("/test")
        async def _endpoint() -> None:
            msg = "No capture device found"
            raise AudioDeviceError(msg)

        response = client.get("/test")
        assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
        assert response.json()["detail"] == "Audio device unavailable"


@pytest.mark.unit
class TestSTTError:
    """Test STTError handler."""

    def test_stt_error_maps_to_service_unavailable(
        self, app: FastAPI, client: TestClient
    ) -> None:
        """STT service errors produce HTTP 503."""

        @app.get("/test")
        async def _endpoint() -> None:
            msg = "Whisper unavailable"
            raise STTError(msg)

        response = client.get("/test")
        assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
        assert response.json()["detail"] == "Speech-to-text service error"


@pytest.mark.unit
class TestLLMError:
    """Test LLMError handler."""

    def test_llm_error_maps_to_service_unavailable(
        self, app: FastAPI, client: TestClient
    ) -> None:
        """LLM service errors produce HTTP 503."""

        @app.get("/test")
        async def _endpoint() -> None:
            msg = "Rate limited"
            raise LLMError(msg)

        response = client.get("/test")
        assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
        assert response.json()["detail"] == "LLM service error"


@pytest.mark.unit
class TestPromptError:
    """Test PromptError handler."""

    def test_prompt_error_maps_to_service_unavailable(
        self, app: FastAPI, client: TestClient
    ) -> None:
        """Prompt source failures produce HTTP 503 instead of the generic domain 422."""

        @app.get("/test")
        async def _endpoint() -> None:
            msg = "Langfuse unreachable"
            raise PromptError(msg)

        response = client.get("/test")
        assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
        assert response.json()["detail"] == "Prompt service error"


@pytest.mark.unit
class TestEkkoError:
    """Test generic EkkoError handler."""

    def test_returns_422_with_generic_message(
        self, app: FastAPI, client: TestClient
    ) -> None:
        """Domain errors produce masked HTTP 422 responses."""

        @app.get("/test")
        async def _endpoint() -> None:
            msg = "Internal domain logic detail"
            raise EkkoError(msg)

        response = client.get("/test")
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
        assert response.json()["detail"] == "Request could not be processed"


@pytest.mark.unit
class TestUnhandledException:
    """Test generic Exception handler."""

    def test_returns_500_with_generic_message(
        self, app: FastAPI, client: TestClient
    ) -> None:
        """Unhandled exceptions produce masked HTTP 500 responses."""

        @app.get("/test")
        async def _endpoint() -> None:
            msg = "Something unexpected"
            raise RuntimeError(msg)

        response = client.get("/test")
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert response.json()["detail"] == "Internal server error"
