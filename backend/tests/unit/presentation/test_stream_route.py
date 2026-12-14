"""Recording commands must drain final speech and permit another recording."""

from __future__ import annotations

from dataclasses import dataclass, field

from fastapi import FastAPI, status
from fastapi.testclient import TestClient

from ekko.application.services.recording_session_manager import RecordingSessionManager
from ekko.core.enums import StreamCommand, StreamReply
from ekko.core.value_objects import SOURCE_MICROPHONE, TranscriptSegment
from ekko.presentation.api.routes.stream import router


@dataclass(kw_only=True, slots=True)
class _Controller:
    commands: list[str] = field(default_factory=list)
    reply: str | None = None

    async def device_check(self) -> None:
        """The deterministic capture device is present."""

    async def send_command(self, command: str) -> str:
        self.commands.append(command)
        if self.reply is not None:
            return self.reply
        return (
            StreamReply.STARTED
            if command == StreamCommand.START_STREAM
            else StreamReply.PAUSED
        )


class _Speech:
    def __init__(self, manager: RecordingSessionManager, events: list[str]):
        """Capture final callbacks into the real session manager."""
        self.manager = manager
        self.events = events

    async def start(self) -> None:
        self.events.append("start")

    async def ensure_queue(self, name: str) -> None:
        self.events.append(name)

    async def stop(self) -> None:
        self.events.append("stop")
        await self.manager.add_segment(
            TranscriptSegment(text="Final utterance.", source=SOURCE_MICROPHONE)
        )


def _client() -> tuple[TestClient, _Controller, list[str]]:
    app = FastAPI()
    app.include_router(router)
    manager = RecordingSessionManager()
    controller = _Controller()
    events: list[str] = []

    async def drain() -> None:
        events.append("drain")
        await manager.add_segment(
            TranscriptSegment(text="Drained PCM.", source=SOURCE_MICROPHONE)
        )

    app.state.controller = controller
    app.state.session_manager = manager
    app.state.stt = _Speech(manager, events)
    app.state.audio_ready = True
    app.state.drain_audio = drain
    return TestClient(app), controller, events


def test_stop_drains_final_speech_and_is_idempotent() -> None:
    """The stop response includes audio-drain and SDK-stop callbacks exactly once."""
    client, controller, events = _client()
    assert client.post("/stream/start").status_code == status.HTTP_200_OK
    assert client.post("/stream/start").status_code == status.HTTP_409_CONFLICT
    response = client.post("/stream/stop")
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["final_transcript"] == "Drained PCM. Final utterance."
    assert response.json()["segment_count"] == 2
    assert events[-2:] == ["drain", "stop"]
    assert client.post("/stream/stop").json() == response.json()
    assert controller.commands == [
        StreamCommand.START_STREAM,
        StreamCommand.PAUSE_STREAM,
    ]
    assert client.post("/stream/start").status_code == status.HTTP_200_OK
    next_recording = client.post("/stream/stop").json()
    assert next_recording["session_id"] != response.json()["session_id"]
    assert next_recording["segment_count"] == 2


def test_pause_requires_active_capture() -> None:
    """An idle pause cannot report success; a real pause acknowledges capture."""
    client, controller, _ = _client()
    assert client.post("/stream/pause").status_code == status.HTTP_400_BAD_REQUEST
    client.post("/stream/start")
    assert client.post("/stream/pause").json() == {"status": "paused"}
    assert controller.commands[-1] == StreamCommand.PAUSE_STREAM
    assert client.get("/stream/status").json()["current_state"] == "paused"
    assert client.post("/stream/stop").status_code == status.HTTP_200_OK


def test_disabled_audio_is_explicit() -> None:
    """A missing controller returns unavailable, never a fake recording."""
    app = FastAPI()
    app.include_router(router)
    app.state.session_manager = RecordingSessionManager()
    client = TestClient(app)
    assert (
        client.post("/stream/start").status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    )
    assert client.get("/stream/status").json()["disabled"] is True


def test_status_and_inactive_stop() -> None:
    """Readiness is real runtime state; no recording cannot be finalized."""
    client, _, _ = _client()
    state = client.get("/stream/status").json()
    assert state["current_state"] == "idle"
    assert state["ready"] is True
    assert state["session_id"] is None
    assert client.post("/stream/stop").status_code == status.HTTP_400_BAD_REQUEST
