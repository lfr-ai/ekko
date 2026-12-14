"""Server-sent transcript events scoped to one transient recording."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Annotated

from fastapi import APIRouter, Depends
from fastapi.sse import EventSourceResponse, ServerSentEvent

from ekko.application.services import TranscriptBroadcaster
from ekko.application.services.recording_session_manager import (
    RecordingSessionManager,
    SessionState,
)
from ekko.presentation.api.dependencies import (
    get_session_manager,
    get_transcript_broadcaster,
)
from ekko.presentation.api.enums import APIRoute, APITag
from ekko.presentation.api.schemas.transcript import (
    StreamFinalizedEvent,
    TranscriptResponse,
)

if TYPE_CHECKING:
    from collections.abc import AsyncIterable

    from ekko.core.value_objects import TranscriptSegment

_SESSION_CHECK_SECONDS = 1
router = APIRouter(tags=[APITag.TRANSCRIPT])
type TranscriptBroadcasterDependency = Annotated[
    TranscriptBroadcaster, Depends(get_transcript_broadcaster)
]
type SessionManagerDependency = Annotated[
    RecordingSessionManager, Depends(get_session_manager)
]


def _transcript_event(
    segment: TranscriptSegment, session_id: str | None
) -> ServerSentEvent:
    return ServerSentEvent(
        event="transcript",
        data=TranscriptResponse(
            text=segment.text,
            source=segment.source,
            timestamp=segment.timestamp,
            session_id=session_id,
        ),
    )


async def _next_segment(
    queue: asyncio.Queue[TranscriptSegment],
) -> TranscriptSegment | None:
    """Periodically check finalization even when no further speech arrives."""
    try:
        return await asyncio.wait_for(queue.get(), timeout=_SESSION_CHECK_SECONDS)
    except TimeoutError:
        return None


@router.get(
    APIRoute.TRANSCRIPT_STREAM, response_class=EventSourceResponse, response_model=None
)
async def transcript_stream(
    broadcaster: TranscriptBroadcasterDependency,
    session_manager: SessionManagerDependency,
) -> AsyncIterable[ServerSentEvent]:
    """Replay the active transcript, then stream until that recording completes."""
    async with broadcaster.subscribe() as queue:
        initial = await session_manager.get_state()
        session_id = initial.session_id
        if session_id is None:
            return
        for segment in initial.segments:
            yield _transcript_event(segment, session_id)
        async for event in _live_events(queue, session_manager, session_id):
            yield event


async def _live_events(
    queue: asyncio.Queue[TranscriptSegment],
    manager: RecordingSessionManager,
    session_id: str,
) -> AsyncIterable[ServerSentEvent]:
    """Keep live event consumption isolated from the initial replay."""
    while True:
        state = await manager.get_state()
        if state.session_id != session_id:
            return
        if state.state is SessionState.STOPPED and queue.empty():
            yield ServerSentEvent(
                event="stream_finalized",
                data=StreamFinalizedEvent(
                    session_id=session_id,
                    total_segments=state.segment_count,
                ),
            )
            return
        segment = await _next_segment(queue)
        if segment is None:
            continue
        state = await manager.get_state()
        if state.session_id != session_id:
            return
        yield _transcript_event(segment, session_id)
