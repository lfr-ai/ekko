"""Transient recording state, retained until the next recording begins."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum, auto, unique
import logging
from typing import TYPE_CHECKING, final
from uuid import uuid4

if TYPE_CHECKING:
    from ekko.core.value_objects import TranscriptSegment

_MAX_SEGMENTS = 1000
# JSON escaping can expand text sixfold; stay within the API's 1 MiB body limit.
_MAX_TRANSCRIPT_BYTES = 128 * 1024
_logger = logging.getLogger(__name__)


@unique
class SessionState(StrEnum):
    """Recording lifecycle visible to API consumers."""

    IDLE = auto()
    RECORDING = auto()
    PAUSED = auto()
    STOPPED = auto()


class SessionError(ValueError):
    """Recording operation conflicts with the current lifecycle."""


@dataclass(frozen=True, kw_only=True, slots=True)
class RecordingSession:
    """Immutable snapshot of a transient recording."""

    session_id: str | None
    state: SessionState
    started_at: datetime | None
    stopped_at: datetime | None
    segments: tuple[TranscriptSegment, ...]
    overflowed: bool = False

    @property
    def segment_count(self) -> int:
        """Number of finalized speech segments."""
        return len(self.segments)

    @property
    def duration_seconds(self) -> float:
        """Wall-clock recording duration, stable after completion."""
        if self.started_at is None:
            return 0.0
        end = self.stopped_at or datetime.now(UTC)
        return max(0.0, (end - self.started_at).total_seconds())


@final
class RecordingSessionManager:
    """Serialize lifecycle commands separately from incoming speech callbacks."""

    def __init__(
        self,
        *,
        max_segments: int = _MAX_SEGMENTS,
        max_transcript_bytes: int = _MAX_TRANSCRIPT_BYTES,
    ):
        """Bound transient transcript storage by segment count and UTF-8 bytes.

        Args:
            max_segments (int): Maximum retained speech segments.
            max_transcript_bytes (int): Maximum UTF-8 transcript size.
        """
        self.operation_lock = asyncio.Lock()
        self._max_segments = max_segments
        self._max_transcript_bytes = max_transcript_bytes
        self._session_id: str | None = None
        self._segments: list[TranscriptSegment] = []
        self._total_bytes = 0
        self._state = SessionState.IDLE
        self._started_at: datetime | None = None
        self._stopped_at: datetime | None = None
        self._overflowed = False

    async def start(self) -> str:
        """Begin a clean recording without overwriting an active one."""
        if self._state in (SessionState.RECORDING, SessionState.PAUSED):
            msg = "A recording is already active."
            raise SessionError(msg)
        await self.reset()
        self._session_id = str(uuid4())
        self._state = SessionState.RECORDING
        self._started_at = datetime.now(UTC)
        return self._session_id

    async def pause(self) -> None:
        """Mark capture paused while allowing final speech callbacks."""
        if self._state is not SessionState.RECORDING:
            msg = "No recording is active."
            raise SessionError(msg)
        self._state = SessionState.PAUSED

    async def add_segment(self, segment: TranscriptSegment) -> None:
        """Retain a finalized segment on the application's event loop."""
        if self._state not in (SessionState.RECORDING, SessionState.PAUSED):
            return
        segment_bytes = len(segment.text.encode("utf-8")) + 1
        if (
            len(self._segments) >= self._max_segments
            or self._total_bytes + segment_bytes > self._max_transcript_bytes
        ):
            if not self._overflowed:
                _logger.error("Recording transcript capacity exceeded")
            self._overflowed = True
            return
        self._segments.append(segment)
        self._total_bytes += segment_bytes

    async def stop(self) -> RecordingSession:
        """Seal a recording only after its audio and speech callbacks drain."""
        if self._state is SessionState.IDLE:
            msg = "Cannot stop without an active recording session."
            raise SessionError(msg)
        if self._state is not SessionState.STOPPED:
            self._state = SessionState.STOPPED
            self._stopped_at = datetime.now(UTC)
        return await self.get_state()

    async def reset(self) -> None:
        """Discard the previous recording before starting another."""
        self._session_id = None
        self._segments.clear()
        self._total_bytes = 0
        self._state = SessionState.IDLE
        self._started_at = None
        self._stopped_at = None
        self._overflowed = False

    async def get_state(self) -> RecordingSession:
        """Snapshot state without blocking speech callbacks during finalization."""
        return RecordingSession(
            session_id=self._session_id,
            state=self._state,
            started_at=self._started_at,
            stopped_at=self._stopped_at,
            segments=tuple(self._segments),
            overflowed=self._overflowed,
        )
