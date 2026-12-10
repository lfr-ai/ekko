"""Presentation-layer enumerations."""

from __future__ import annotations

from enum import StrEnum, unique
from http import HTTPStatus


@unique
class APIRoute(StrEnum):
    """HTTP route paths served by the API."""

    HEALTH = "/health"
    DOCS = "/docs"
    REDOC = "/redoc"
    OPENAPI_JSON = "/openapi.json"
    PROMPTS = "/prompts"
    PII_ANONYMIZE = "/pii/anonymize"
    SUMMARIZE = "/summarize"
    START_STREAM = "/stream/start"
    PAUSE_STREAM = "/stream/pause"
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
    APITag.TRANSCRIPT: "Live transcript WebSocket stream",
}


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
        INTERNAL_ERROR (str): Unexpected server-side error.
        CONFIGURATION_ERROR (str): Server configuration is invalid or incomplete.
        AUDIO_DEVICE_UNAVAILABLE (str): No usable audio capture device.
        STREAM_CONTROLLER_UNAVAILABLE (str): Audio streaming is disabled.
        STT_SERVICE_ERROR (str): Speech-to-text service failed.
        PII_ANONYMIZER_UNAVAILABLE (str): Mandatory PII anonymization failed.
        LLM_SERVICE_ERROR (str): LLM service failed.
        PROMPT_SERVICE_ERROR (str): Prompt template source failed.
    """

    REQUEST_VALIDATION_FAILURE = "Request validation error"
    REQUEST_NOT_PROCESSABLE = "Request could not be processed"
    INTERNAL_ERROR = "Internal server error"
    CONFIGURATION_ERROR = "Configuration error"
    AUDIO_DEVICE_UNAVAILABLE = "Audio device unavailable"
    STREAM_CONTROLLER_UNAVAILABLE = "Stream controller unavailable"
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
        HTTPStatus.UNPROCESSABLE_CONTENT: (
            StandardErrorDetail.REQUEST_VALIDATION_FAILURE,
            StandardErrorDetail.REQUEST_NOT_PROCESSABLE,
        ),
        HTTPStatus.INTERNAL_SERVER_ERROR: (
            StandardErrorDetail.INTERNAL_ERROR,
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
