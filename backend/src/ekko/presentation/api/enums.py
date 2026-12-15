"""Presentation-layer enumerations."""

from __future__ import annotations

from enum import StrEnum, unique
from http import HTTPStatus


@unique
class APIRoute(StrEnum):
    """HTTP route paths served by the API."""

    HEALTH = "/health"
    READINESS = "/readiness"
    DOCS = "/docs"
    REDOC = "/redoc"
    OPENAPI_JSON = "/openapi.json"
    PROMPTS = "/prompts"
    PII_ANONYMIZE = "/pii/anonymize"
    SUMMARIZE = "/summarize"
    START_STREAM = "/stream/start"
    PAUSE_STREAM = "/stream/pause"
    STOP_STREAM = "/stream/stop"
    STREAM_STATUS = "/stream/status"
    TRANSCRIPT_STREAM = "/transcripts/stream"


@unique
class APITag(StrEnum):
    """OpenAPI tags grouping the routes; each router uses exactly one."""

    HEALTH = "health"
    PII = "pii"
    PROMPTS = "prompts"
    STREAM = "stream"
    SUMMARIZE = "summarize"
    TRANSCRIPT = "transcript"

    @property
    def description(self) -> str:
        """OpenAPI description shown for this tag."""
        return _TAG_DESCRIPTIONS[self]


_TAG_DESCRIPTIONS = {
    APITag.HEALTH: "Liveness probe",
    APITag.PII: "PII anonymization",
    APITag.PROMPTS: "Prompt catalog",
    APITag.STREAM: "Audio capture stream control",
    APITag.SUMMARIZE: "Conversation summarization",
    APITag.TRANSCRIPT: "Live transcript stream",
}


@unique
class ASGIScopeType(StrEnum):
    """ASGI connection scope types handled by the middleware stack."""

    HTTP = "http"
    WEBSOCKET = "websocket"


@unique
class ASGIMessageType(StrEnum):
    """ASGI send-channel message types inspected by the middleware stack."""

    HTTP_RESPONSE_START = "http.response.start"


@unique
class StreamStatus(StrEnum):
    """Audio stream state reported by the stream-control endpoints."""

    STARTED = "started"
    PAUSED = "paused"


@unique
class StandardErrorDetail(StrEnum):
    """Client-facing API error details.

    Members:
        REQUEST_VALIDATION_FAILURE (str): Request validation failed.
        REQUEST_NOT_PROCESSABLE (str): A domain rule rejected the request.
        CONTENT_TOO_LARGE (str): Request body exceeded the maximum allowed size.
        INTERNAL_ERROR (str): Unexpected server-side error.
        RESPONSE_VALIDATION_FAILURE (str): A response failed its declared schema.
        CONFIGURATION_ERROR (str): Server configuration is invalid or incomplete.
        AUDIO_DEVICE_UNAVAILABLE (str): No usable audio capture device.
        STREAM_CONTROLLER_UNAVAILABLE (str): Audio streaming is disabled.
        STREAM_INACTIVE (str): No active recording session to stop.
        STT_SERVICE_ERROR (str): Speech-to-text service failed.
        PII_ANONYMIZER_UNAVAILABLE (str): Mandatory PII anonymization failed.
        LLM_SERVICE_ERROR (str): LLM service failed.
        PROMPT_SERVICE_ERROR (str): Prompt template source failed.
    """

    REQUEST_VALIDATION_FAILURE = "Request validation error"
    REQUEST_NOT_PROCESSABLE = "Request could not be processed"
    # Matches the phrase Starlette's body-limit middleware sends on overflow.
    CONTENT_TOO_LARGE = HTTPStatus.CONTENT_TOO_LARGE.phrase
    INTERNAL_ERROR = "Internal server error"
    RESPONSE_VALIDATION_FAILURE = "Internal response validation failure"
    CONFIGURATION_ERROR = "Configuration error"
    AUDIO_DEVICE_UNAVAILABLE = "Audio device unavailable"
    STREAM_CONTROLLER_UNAVAILABLE = "Stream controller unavailable"
    STREAM_INACTIVE = "No active recording session"
    RECORDING_CONFLICT = "A recording is already active"
    STT_SERVICE_ERROR = "Speech-to-text service error"
    PII_ANONYMIZER_UNAVAILABLE = "PII anonymization unavailable"
    LLM_SERVICE_ERROR = "LLM service error"
    PROMPT_SERVICE_ERROR = "Prompt service error"

    @property
    def status_code(self) -> HTTPStatus:
        """HTTP status sent with this detail."""
        return _STATUS_CODES[self]


_STATUS_CODES = {
    detail: status_code
    for status_code, details in {
        HTTPStatus.CONTENT_TOO_LARGE: (StandardErrorDetail.CONTENT_TOO_LARGE,),
        HTTPStatus.UNPROCESSABLE_CONTENT: (
            StandardErrorDetail.REQUEST_VALIDATION_FAILURE,
            StandardErrorDetail.REQUEST_NOT_PROCESSABLE,
        ),
        HTTPStatus.BAD_REQUEST: (StandardErrorDetail.STREAM_INACTIVE,),
        HTTPStatus.CONFLICT: (StandardErrorDetail.RECORDING_CONFLICT,),
        HTTPStatus.INTERNAL_SERVER_ERROR: (
            StandardErrorDetail.INTERNAL_ERROR,
            StandardErrorDetail.RESPONSE_VALIDATION_FAILURE,
            StandardErrorDetail.CONFIGURATION_ERROR,
        ),
        HTTPStatus.SERVICE_UNAVAILABLE: (
            StandardErrorDetail.AUDIO_DEVICE_UNAVAILABLE,
            StandardErrorDetail.STREAM_CONTROLLER_UNAVAILABLE,
            StandardErrorDetail.STT_SERVICE_ERROR,
            StandardErrorDetail.PII_ANONYMIZER_UNAVAILABLE,
            StandardErrorDetail.LLM_SERVICE_ERROR,
            StandardErrorDetail.PROMPT_SERVICE_ERROR,
        ),
    }.items()
    for detail in details
}
