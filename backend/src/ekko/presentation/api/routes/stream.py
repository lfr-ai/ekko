"""Audio stream control endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from ekko.core.enums import StreamCommand
from ekko.core.ports import AudioStreamerControllerPort
from ekko.presentation.api.dependencies import get_stream_controller
from ekko.presentation.api.enums import (
    APIRoute,
    APITag,
    StandardErrorDetail,
    StreamStatus,
)
from ekko.presentation.api.responses import error_responses
from ekko.presentation.api.schemas.responses import StreamResponse

router = APIRouter(
    tags=[APITag.STREAM],
    responses=error_responses(
        StandardErrorDetail.STREAM_CONTROLLER_UNAVAILABLE,
        StandardErrorDetail.AUDIO_DEVICE_UNAVAILABLE,
    ),
)

type StreamControllerDependency = Annotated[
    AudioStreamerControllerPort,
    Depends(get_stream_controller),
]


@router.post(APIRoute.START_STREAM)
async def start_stream(controller: StreamControllerDependency) -> StreamResponse:
    """Start audio streaming."""
    await controller.device_check()
    await controller.send_command(StreamCommand.START_STREAM)
    return StreamResponse(status=StreamStatus.STARTED)


@router.post(APIRoute.PAUSE_STREAM)
async def pause_stream(controller: StreamControllerDependency) -> StreamResponse:
    """Pause audio streaming."""
    await controller.send_command(StreamCommand.PAUSE_STREAM)
    return StreamResponse(status=StreamStatus.PAUSED)
