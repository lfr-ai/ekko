"""Common response schemas for API endpoints."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from ekko.presentation.api.enums import StreamStatus


class HealthDetails(BaseModel):
    """Audio-server diagnostics reported by the health check."""

    model_config = ConfigDict(frozen=True)

    sys_server_listening: bool
    mic_server_listening: bool


class HealthResponse(BaseModel):
    """Health check response with liveness and diagnostics."""

    model_config = ConfigDict(frozen=True)

    ok: bool
    details: HealthDetails


class StreamResponse(BaseModel):
    """Stream control response with the resulting stream state."""

    model_config = ConfigDict(frozen=True)

    status: StreamStatus
