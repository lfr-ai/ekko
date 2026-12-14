"""Tests for live transcript SSE serialization."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime

import pytest

from ekko.application.services import TranscriptBroadcaster
from ekko.application.services.recording_session_manager import RecordingSessionManager
from ekko.core.value_objects import TranscriptSegment
from ekko.presentation.api.routes.transcript import transcript_stream


@pytest.mark.unit
@pytest.mark.asyncio
async def test_transcript_stream_yields_typed_event() -> None:
    """Serialize a broadcast transcript as one named SSE event with session isolation."""
    broadcaster = TranscriptBroadcaster()
    session_manager = RecordingSessionManager()
    await session_manager.start()
    stream = transcript_stream(broadcaster, session_manager)
    pending_event = asyncio.create_task(anext(stream))
    await asyncio.sleep(0)

    broadcaster.publish(
        TranscriptSegment(
            text="hello",
            source="system",
            timestamp=datetime(2026, 1, 1, tzinfo=UTC),
        )
    )
    event = await pending_event
    await stream.aclose()

    assert event.event == "transcript"
    assert event.data.text == "hello"
    assert event.data.source == "system"
    assert event.data.session_id is not None


@pytest.mark.unit
@pytest.mark.asyncio
async def test_transcript_replays_speech_before_subscription_and_finalizes() -> None:
    """The start/SSE handshake gap cannot lose the first utterance."""
    broadcaster = TranscriptBroadcaster()
    manager = RecordingSessionManager()
    session_id = await manager.start()
    await manager.add_segment(TranscriptSegment(text="Early speech.", source="system"))
    await manager.stop()

    events = [event async for event in transcript_stream(broadcaster, manager)]

    assert [event.event for event in events] == ["transcript", "stream_finalized"]
    assert events[0].data.text == "Early speech."
    assert events[0].data.session_id == session_id
    assert events[1].data.total_segments == 1


@pytest.mark.unit
@pytest.mark.asyncio
async def test_transcript_does_not_mix_recording_sessions() -> None:
    """An old connection closes rather than consuming the next recording."""
    broadcaster = TranscriptBroadcaster()
    manager = RecordingSessionManager()
    await manager.start()
    await manager.add_segment(TranscriptSegment(text="First.", source="system"))
    stream = transcript_stream(broadcaster, manager)
    assert (await anext(stream)).data.text == "First."
    await manager.stop()
    await manager.start()
    broadcaster.publish(TranscriptSegment(text="Second.", source="system"))
    with pytest.raises(StopAsyncIteration):
        await anext(stream)
