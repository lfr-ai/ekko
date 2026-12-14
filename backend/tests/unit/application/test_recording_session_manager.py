"""Transient recording lifecycle and bounded authoritative transcript tests."""

import pytest

from ekko.application.services.recording_session_manager import (
    RecordingSessionManager,
    SessionError,
    SessionState,
)
from ekko.core.value_objects import SOURCE_MICROPHONE, TranscriptSegment

pytestmark = [pytest.mark.unit, pytest.mark.asyncio]


async def test_duplicate_start_preserves_recording() -> None:
    """A conflicting request cannot erase an active transcript."""
    manager = RecordingSessionManager()
    session_id = await manager.start()
    segment = TranscriptSegment(text="Decision.", source=SOURCE_MICROPHONE)
    await manager.add_segment(segment)
    with pytest.raises(SessionError, match="already"):
        await manager.start()
    state = await manager.get_state()
    assert state.session_id == session_id
    assert state.segments == (segment,)


async def test_finalization_includes_late_speech_and_is_stable() -> None:
    """Paused capture still accepts SDK final callbacks until sealed."""
    manager = RecordingSessionManager()
    await manager.start()
    await manager.pause()
    segment = TranscriptSegment(text="Final utterance.", source=SOURCE_MICROPHONE)
    await manager.add_segment(segment)
    final = await manager.stop()
    assert final.state is SessionState.STOPPED
    assert final.segments == (segment,)
    assert final.stopped_at is not None
    await manager.add_segment(
        TranscriptSegment(text="Stale callback.", source=SOURCE_MICROPHONE)
    )
    assert await manager.stop() == final


async def test_next_recording_resets_previous_transcript() -> None:
    """A new recording gets its own identifier and empty transient buffer."""
    manager = RecordingSessionManager()
    first = await manager.start()
    await manager.add_segment(TranscriptSegment(text="Old", source=SOURCE_MICROPHONE))
    await manager.stop()
    second = await manager.start()
    state = await manager.get_state()
    assert second != first
    assert state.segments == ()
    assert state.state is SessionState.RECORDING


@pytest.mark.parametrize(
    ("max_segments", "max_bytes", "texts"),
    [(1, 100, ("first", "second")), (10, 3, ("éé",))],
)
async def test_capacity_is_explicit(
    max_segments: int, max_bytes: int, texts: tuple[str, ...]
) -> None:
    """Count and UTF-8 byte limits mark incomplete transcripts as unusable."""
    manager = RecordingSessionManager(
        max_segments=max_segments, max_transcript_bytes=max_bytes
    )
    await manager.start()
    for text in texts:
        await manager.add_segment(
            TranscriptSegment(text=text, source=SOURCE_MICROPHONE)
        )
    assert (await manager.stop()).overflowed
    await manager.start()
    assert not (await manager.get_state()).overflowed


async def test_reset_and_inactive_stop() -> None:
    """A reset removes the session; stopping an idle manager is an error."""
    manager = RecordingSessionManager()
    await manager.start()
    await manager.reset()
    state = await manager.get_state()
    assert state.session_id is None
    assert state.segments == ()
    with pytest.raises(SessionError, match="Cannot stop"):
        await manager.stop()
