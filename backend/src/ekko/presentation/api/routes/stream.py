"""Desktop capture commands and authoritative recording finalization."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Request

from ekko.application.services.recording_session_manager import (
    RecordingSessionManager,
    SessionError,
    SessionState,
)
from ekko.core.enums import AudioQueueName, StreamCommand, StreamReply
from ekko.core.exceptions import STTError
from ekko.core.ports import AudioStreamerControllerPort, STTPort
from ekko.presentation.api.dependencies import (
    get_audio_drain,
    get_session_manager,
    get_stream_controller,
    get_stt_service,
)
from ekko.presentation.api.enums import (
    APIRoute,
    APITag,
    StandardErrorDetail,
    StreamStatus,
)
from ekko.presentation.api.responses import api_error, error_responses
from ekko.presentation.api.schemas.responses import StreamResponse
from ekko.presentation.api.schemas.stream import (
    StreamStatusResponse,
    StreamStopResponse,
)

_PREVIEW_CHARACTERS = 200
_logger = logging.getLogger(__name__)
router = APIRouter(
    tags=[APITag.STREAM],
    responses=error_responses(
        StandardErrorDetail.STREAM_CONTROLLER_UNAVAILABLE,
        StandardErrorDetail.AUDIO_DEVICE_UNAVAILABLE,
        StandardErrorDetail.STT_SERVICE_ERROR,
        StandardErrorDetail.STREAM_INACTIVE,
        StandardErrorDetail.RECORDING_CONFLICT,
    ),
)

type StreamControllerDependency = Annotated[
    AudioStreamerControllerPort, Depends(get_stream_controller)
]
type SessionManagerDependency = Annotated[
    RecordingSessionManager, Depends(get_session_manager)
]
type STTDependency = Annotated[STTPort, Depends(get_stt_service)]
type AudioDrainDependency = Annotated[
    Callable[[], Awaitable[None]], Depends(get_audio_drain)
]


async def _command(
    controller: AudioStreamerControllerPort, command: StreamCommand
) -> None:
    expected = {
        StreamCommand.START_STREAM: StreamReply.STARTED,
        StreamCommand.PAUSE_STREAM: StreamReply.PAUSED,
    }
    try:
        reply = await controller.send_command(command)
    except OSError as exc:
        msg = "Audio capture command failed."
        raise STTError(msg) from exc
    if reply != expected[command]:
        msg = "Audio capture did not acknowledge the command."
        raise STTError(msg)


async def _check_devices(controller: AudioStreamerControllerPort) -> None:
    try:
        await controller.device_check()
    except OSError as exc:
        raise api_error(StandardErrorDetail.AUDIO_DEVICE_UNAVAILABLE) from exc


async def _rollback_start(
    controller: AudioStreamerControllerPort,
    stt: STTPort,
    manager: RecordingSessionManager,
) -> None:
    """Release partially started capture without hiding the original failure."""
    try:
        await _command(controller, StreamCommand.PAUSE_STREAM)
    except STTError:
        _logger.exception("Could not pause capture after a failed start")
    try:
        await stt.stop()
    finally:
        await manager.reset()


@router.post(APIRoute.START_STREAM)
async def start_stream(
    controller: StreamControllerDependency,
    session_manager: SessionManagerDependency,
    stt: STTDependency,
) -> StreamResponse:
    """Start recognition before sending desktop audio."""
    async with session_manager.operation_lock:
        try:
            await session_manager.start()
        except SessionError as exc:
            raise api_error(StandardErrorDetail.RECORDING_CONFLICT) from exc
        try:
            await _check_devices(controller)
            await stt.start()
            await stt.ensure_queue(AudioQueueName.SYSTEM)
            await stt.ensure_queue(AudioQueueName.MICROPHONE)
            await _command(controller, StreamCommand.START_STREAM)
        except Exception:
            await _rollback_start(controller, stt, session_manager)
            raise
    return StreamResponse(status=StreamStatus.STARTED)


@router.post(APIRoute.PAUSE_STREAM)
async def pause_stream(
    controller: StreamControllerDependency, session_manager: SessionManagerDependency
) -> StreamResponse:
    """Pause audio sending without sealing the transcript."""
    async with session_manager.operation_lock:
        state = await session_manager.get_state()
        if state.state is not SessionState.RECORDING:
            raise api_error(StandardErrorDetail.STREAM_INACTIVE)
        await _command(controller, StreamCommand.PAUSE_STREAM)
        await session_manager.pause()
    return StreamResponse(status=StreamStatus.PAUSED)


@router.get(APIRoute.STREAM_STATUS)
async def stream_status(
    request: Request, session_manager: SessionManagerDependency
) -> StreamStatusResponse:
    """Describe capture availability and the current transient recording."""
    ready = bool(getattr(request.app.state, "audio_ready", False))
    state = await session_manager.get_state()
    return StreamStatusResponse(
        ready=ready,
        disabled=not ready,
        current_state=state.state.value,
        session_id=state.session_id,
        recording_started_at=state.started_at,
        segment_count=state.segment_count,
        transcript_preview=" ".join(s.text for s in state.segments)[
            -_PREVIEW_CHARACTERS:
        ],
    )


@router.post(APIRoute.STOP_STREAM)
async def stop_stream(
    controller: StreamControllerDependency,
    session_manager: SessionManagerDependency,
    stt: STTDependency,
    drain_audio: AudioDrainDependency,
) -> StreamStopResponse:
    """Pause capture, drain recognition, then seal the final recording."""
    async with session_manager.operation_lock:
        session = await session_manager.get_state()
        if session.state is SessionState.IDLE:
            raise api_error(StandardErrorDetail.STREAM_INACTIVE)
        if session.state is not SessionState.STOPPED:
            await _command(controller, StreamCommand.PAUSE_STREAM)
            try:
                await drain_audio()
            except TimeoutError as exc:
                msg = "Audio capture did not finish draining."
                raise STTError(msg) from exc
            await stt.stop()
            session = await session_manager.stop()
        if session.overflowed:
            msg = "Recording exceeded transcript capacity; summary was not generated."
            raise STTError(msg)
        if session.session_id is None or session.stopped_at is None:
            msg = "Recording was not finalized."
            raise STTError(msg)
        return StreamStopResponse(
            status="stopped",
            session_id=session.session_id,
            final_transcript=" ".join(s.text for s in session.segments).strip(),
            duration_seconds=session.duration_seconds,
            segment_count=session.segment_count,
            stopped_at=session.stopped_at,
        )
