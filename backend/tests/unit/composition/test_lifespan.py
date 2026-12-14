"""Tests for application lifespan composition."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import final

from fastapi import FastAPI
import pytest

from ekko.composition.lifespan import (
    _close_audio_servers,
    _start_audio_servers,
    create_lifespan,
)
from ekko.config.base import AppConfig
from ekko.config.settings.audio import AudioSettings
from ekko.core.enums import AudioQueueName, Prompt
from ekko.core.exceptions import PromptError, STTError
from ekko.core.value_objects import ResolvedPrompt


@final
@dataclass(kw_only=True, slots=True)
class _RecordingPromptClient:
    """Prompt client stub recording resolved prompts, optionally failing."""

    selector: str = "stub"
    fail: bool = False
    resolved: list[Prompt] = field(default_factory=list)

    def resolve(self, prompt: Prompt) -> ResolvedPrompt:
        """Record and resolve *prompt*, or raise when configured to fail."""
        if self.fail:
            msg = f"{prompt.value} unavailable"
            raise PromptError(msg)
        self.resolved.append(prompt)
        return ResolvedPrompt(prompt=prompt, version="1", text=prompt.value)


@dataclass(frozen=True, kw_only=True, slots=True)
class DisabledAudioContainer:
    """Container stub that exposes only disabled-audio settings."""

    settings: AppConfig
    prompt_client: _RecordingPromptClient

    @property
    def audio_controller(self) -> object:
        """Reject unexpected audio-controller construction."""
        msg = "audio controller must not be constructed when audio is disabled"
        raise AssertionError(msg)


def _disabled_audio_app(prompt_client: _RecordingPromptClient | None = None) -> FastAPI:
    """Build an app whose container serves disabled-audio settings."""
    settings = AppConfig(audio=AudioSettings(disabled=True), _env_file=None)
    app = FastAPI()
    app.state.container = DisabledAudioContainer(
        settings=settings, prompt_client=prompt_client or _RecordingPromptClient()
    )
    return app


@pytest.mark.unit
@pytest.mark.asyncio
async def test_create_lifespan_when_audio_disabled_skips_audio_and_stt_construction() -> (
    None
):
    """Start the application without native audio or speech dependencies."""
    app = _disabled_audio_app()

    async with create_lifespan(app):
        assert not hasattr(app.state, "controller")
        assert not hasattr(app.state, "stt")


@pytest.mark.unit
@pytest.mark.asyncio
async def test_create_lifespan_prefetches_every_prompt() -> None:
    """Resolve every managed prompt during startup to warm the cache."""
    prompt_client = _RecordingPromptClient()
    app = _disabled_audio_app(prompt_client)

    async with create_lifespan(app):
        assert set(prompt_client.resolved) == set(Prompt)


@pytest.mark.unit
@pytest.mark.asyncio
async def test_create_lifespan_fails_startup_when_prompt_unavailable() -> None:
    """Fail startup closed when the prompt source cannot serve a prompt."""
    app = _disabled_audio_app(_RecordingPromptClient(fail=True))

    with pytest.raises(PromptError):
        async with create_lifespan(app):
            pass


@final
@dataclass(kw_only=True, slots=True)
class _RecordingStt:
    """STT stub recording bytes forwarded by the audio receivers."""

    received: asyncio.Queue[tuple[str, bytes]] = field(default_factory=asyncio.Queue)
    fail: bool = False

    async def accept_bytes(self, queue_name: str, data: bytes) -> None:
        """Record forwarded audio bytes."""
        await self.received.put((queue_name, data))
        if self.fail:
            msg = "Speech input failed"
            raise STTError(msg)


def _free_audio_base_port() -> int:
    """Find a base port whose system and microphone offsets are both bindable."""
    import socket

    for _ in range(50):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            base = probe.getsockname()[1] - 2
        try:
            with socket.socket() as sys_sock, socket.socket() as mic_sock:
                sys_sock.bind(("127.0.0.1", base + 1))
                mic_sock.bind(("127.0.0.1", base + 2))
        except OSError:
            continue
        return base
    msg = "no free audio port pair found"
    raise RuntimeError(msg)


@pytest.mark.unit
@pytest.mark.asyncio
async def test_start_audio_servers_forwards_microphone_bytes_to_stt() -> None:
    """Start the audio receivers without importing native capture modules."""
    settings = AppConfig(
        audio=AudioSettings(streamer_tcp_port=_free_audio_base_port()),
        _env_file=None,
    )
    app = FastAPI()
    app.state.stt = _RecordingStt()
    await _start_audio_servers(app, settings=settings, host="127.0.0.1")
    try:
        mic_port = app.state.mic_server.sockets[0].getsockname()[1]
        _, writer = await asyncio.open_connection("127.0.0.1", mic_port)
        writer.write(b"pcm")
        await writer.drain()
        writer.close()
        await writer.wait_closed()

        queue_name, data = await asyncio.wait_for(
            app.state.stt.received.get(), timeout=5
        )
    finally:
        await _close_audio_servers(app)

    assert (queue_name, data) == (AudioQueueName.MICROPHONE, b"pcm")


@pytest.mark.unit
@pytest.mark.asyncio
@pytest.mark.parametrize("timed_out", [False, True])
async def test_audio_drain_failure_cannot_succeed_on_retry(
    timed_out: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Retrying stop must not turn lost or cancelled audio into a partial summary."""
    monkeypatch.setattr("ekko.composition.lifespan._AUDIO_DRAIN_TIMEOUT_SECONDS", 0.01)
    settings = AppConfig(
        audio=AudioSettings(streamer_tcp_port=_free_audio_base_port()),
        _env_file=None,
    )
    app = FastAPI()
    app.state.stt = _RecordingStt(fail=not timed_out)
    await _start_audio_servers(app, settings=settings, host="127.0.0.1")
    _, writer = await asyncio.open_connection(
        "127.0.0.1", settings.audio.streamer_tcp_port + 2
    )
    try:
        writer.write(b"pcm")
        await writer.drain()
        await asyncio.wait_for(app.state.stt.received.get(), timeout=5)

        with pytest.raises(
            TimeoutError if timed_out else STTError,
            match="^$" if timed_out else "transcript may be incomplete",
        ):
            await app.state.drain_audio()
        with pytest.raises(STTError, match="transcript may be incomplete"):
            await app.state.drain_audio()
    finally:
        writer.close()
        await writer.wait_closed()
        await _close_audio_servers(app)
