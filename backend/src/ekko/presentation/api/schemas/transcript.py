"""Live transcript API schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TranscriptResponse(BaseModel):
    """One live transcript segment."""

    model_config = ConfigDict(frozen=True)

    text: str
    source: str
    timestamp: datetime
    session_id: str | None = Field(
        default=None,
        description="Session UUID for session isolation (stale segments excluded).",
    )


class StreamFinalizedEvent(BaseModel):
    """Terminal event indicating session finalization."""

    model_config = ConfigDict(frozen=True)

    session_id: str = Field(description="Session UUID that was finalized.")
    total_segments: int = Field(description="Total segments in the finalized session.")
    transcript_complete: bool = Field(
        default=True, description="Always True, marks stream end."
    )
