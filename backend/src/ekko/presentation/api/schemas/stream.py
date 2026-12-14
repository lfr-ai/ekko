"""Stream status and stop response schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class StreamStatusResponse(BaseModel):
    """Current recording stream readiness and state."""

    model_config = ConfigDict(frozen=True)

    ready: bool = Field(description="True if audio streaming controller is available.")
    disabled: bool = Field(
        description="True if audio streaming is disabled via config."
    )
    current_state: str = Field(
        description="Current session state: IDLE, RECORDING, PAUSED, or STOPPED."
    )
    session_id: str | None = Field(
        default=None, description="Active session UUID, or null if IDLE."
    )
    recording_started_at: datetime | None = Field(
        default=None,
        description="Timestamp when current recording started, or null if IDLE.",
    )
    segment_count: int = Field(
        default=0,
        description="Number of transcript segments collected in current session.",
    )
    transcript_preview: str = Field(
        default="",
        description="Last 200 characters of transcript, or empty if no segments.",
    )


class StreamStopResponse(BaseModel):
    """Final recording state and transcript after stop."""

    model_config = ConfigDict(frozen=True)

    status: str = Field(description="Always 'stopped'.")
    session_id: str = Field(description="Session UUID of the completed recording.")
    final_transcript: str = Field(description="Complete concatenated transcript.")
    duration_seconds: float = Field(description="Total recording duration in seconds.")
    segment_count: int = Field(description="Total segments collected.")
    stopped_at: datetime = Field(description="Timestamp when recording was stopped.")
