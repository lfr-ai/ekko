"""Health and readiness probes."""

from __future__ import annotations

from fastapi import APIRouter, Request

from ekko.presentation.api.enums import APIRoute, APITag
from ekko.presentation.api.schemas.responses import HealthDetails, HealthResponse

router = APIRouter(tags=[APITag.HEALTH])


@router.get(APIRoute.READINESS, include_in_schema=False)
@router.get(APIRoute.HEALTH)
async def health(request: Request) -> HealthResponse:
    """Process liveness and audio-server diagnostics without dependency I/O."""
    state = request.app.state
    return HealthResponse(
        ok=True,
        details=HealthDetails(
            sys_server_listening=bool(getattr(state, "sys_server", None)),
            mic_server_listening=bool(getattr(state, "mic_server", None)),
        ),
    )
