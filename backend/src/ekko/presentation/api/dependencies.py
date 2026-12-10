"""Typed FastAPI dependencies for runtime application state."""

from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi import (
    Request,  # noqa: TC002  # FastAPI resolves dependency annotations at runtime
)

from ekko.presentation.api.enums import StandardErrorDetail
from ekko.presentation.api.responses import api_error

if TYPE_CHECKING:
    from ekko.application.services import (
        PIIService,
        PromptCatalogService,
        SummarizerService,
        TranscriptBroadcaster,
    )
    from ekko.core.ports import AudioStreamerControllerPort


def get_stream_controller(request: Request) -> AudioStreamerControllerPort:
    """Resolve the configured stream controller, raising ``HTTPException`` when audio streaming is unavailable."""
    controller = getattr(request.app.state, "controller", None)
    if controller is None:
        raise api_error(StandardErrorDetail.STREAM_CONTROLLER_UNAVAILABLE)
    return controller


def get_pii_service(request: Request) -> PIIService:
    """Resolve the configured PII service."""
    return request.app.state.pii_service


def get_prompt_catalog_service(request: Request) -> PromptCatalogService:
    """Resolve the prompt catalog service."""
    return request.app.state.prompt_catalog_service


def get_summarizer_service(request: Request) -> SummarizerService:
    """Resolve the configured summarizer service."""
    return request.app.state.summarizer_service


def get_transcript_broadcaster(request: Request) -> TranscriptBroadcaster:
    """Resolve the live transcript broadcaster."""
    return request.app.state.transcript_broadcaster
