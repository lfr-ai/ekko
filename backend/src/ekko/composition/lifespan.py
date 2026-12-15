"""FastAPI application lifespan management.

Extracted from app_factory to keep composition concerns separated.
Manages startup/shutdown of audio, STT, and background services, and
pre-fetches managed prompts so a misconfigured prompt source fails startup.
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
import logging
from typing import TYPE_CHECKING

from ekko.core.enums import AudioQueueName, Prompt
from ekko.core.exceptions import STTError
from ekko.infrastructure.audio_streamer.audio_streamer_controller import (
    FRAMES_PER_BUFFER,
)

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

    from fastapi import FastAPI

    from ekko.config.base import AppConfig
    from ekko.core.ports import PromptPort
    from ekko.core.value_objects import TranscriptSegment

_logger = logging.getLogger(__name__)

_SYSTEM_AUDIO_PORT_OFFSET = 1
_MICROPHONE_PORT_OFFSET = 2
_PCM16_BYTES_PER_SAMPLE = 2
_AUDIO_DRAIN_TIMEOUT_SECONDS = 10


# ── Lifespan helpers ─────────────────────────────────────────


async def _receive_audio(
    *,
    app: FastAPI,
    settings: AppConfig,
    reader: asyncio.StreamReader,
    writer: asyncio.StreamWriter,
    queue_name: str,
    errors: list[Exception],
) -> None:
    """Forward PCM until EOF, retaining failures so finalization fails closed."""
    try:
        while data := await reader.read(
            FRAMES_PER_BUFFER * _PCM16_BYTES_PER_SAMPLE * settings.audio.channels
        ):
            await app.state.stt.accept_bytes(queue_name, data)
    except Exception as exc:
        errors.append(exc)
        _logger.exception("Audio receiver failed", extra={"queue_name": queue_name})
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except OSError as exc:
            errors.append(exc)
            _logger.exception(
                "Failed to close audio writer", extra={"queue_name": queue_name}
            )


async def _start_audio_servers(
    app: FastAPI,
    *,
    settings: AppConfig,
    host: str,
) -> None:
    """Start TCP audio receivers and track draining independently of SDK stop."""
    sys_port = settings.audio.streamer_tcp_port + _SYSTEM_AUDIO_PORT_OFFSET
    mic_port = settings.audio.streamer_tcp_port + _MICROPHONE_PORT_OFFSET
    receivers: set[asyncio.Task[None]] = set()
    errors: list[Exception] = []

    def receive(
        reader: asyncio.StreamReader, writer: asyncio.StreamWriter, queue_name: str
    ) -> None:
        task = asyncio.create_task(
            _receive_audio(
                app=app,
                settings=settings,
                reader=reader,
                writer=writer,
                queue_name=queue_name,
                errors=errors,
            )
        )
        receivers.add(task)
        task.add_done_callback(receivers.discard)

    async def drain_audio() -> None:
        if receivers:
            try:
                await asyncio.wait_for(
                    asyncio.gather(*tuple(receivers)),
                    timeout=_AUDIO_DRAIN_TIMEOUT_SECONDS,
                )
            except TimeoutError as exc:
                errors.append(exc)
                raise
        if errors:
            error = errors[0]
            msg = "Audio receiver failed; transcript may be incomplete."
            raise STTError(msg) from error

    app.state.drain_audio = drain_audio

    app.state.sys_server = await asyncio.start_server(
        lambda r, w: receive(r, w, AudioQueueName.SYSTEM),
        host,
        sys_port,
    )
    app.state.mic_server = await asyncio.start_server(
        lambda r, w: receive(r, w, AudioQueueName.MICROPHONE),
        host,
        mic_port,
    )
    _logger.info(
        "Audio servers listening",
        extra={
            "host": host,
            "system_port": sys_port,
            "microphone_port": mic_port,
        },
    )


async def _close_audio_servers(app: FastAPI) -> None:
    """Close any audio TCP servers that were started."""
    for server_name in ("sys_server", "mic_server"):
        server = getattr(app.state, server_name, None)
        if server is not None:
            server.close()
            await server.wait_closed()
            setattr(app.state, server_name, None)


async def _shutdown_services(app: FastAPI) -> None:
    """Gracefully stop audio controller, STT, and TCP servers."""
    if hasattr(app.state, "controller"):
        await app.state.controller.stop()
    if hasattr(app.state, "stt"):
        await app.state.stt.stop()

    await _close_audio_servers(app)


async def _start_audio_runtime(*, app: FastAPI, settings: AppConfig) -> None:
    """Start audio runtime components and degrade gracefully on startup failures."""
    try:
        await _start_audio_servers(app, settings=settings, host=settings.server.host)
        await app.state.controller.start()
        app.state.audio_ready = True
    except OSError as exc:
        await _close_audio_servers(app)
        _logger.warning(
            "Audio runtime disabled", extra={"reason": "startup_os_error"}, exc_info=exc
        )
    except Exception as exc:  # audio runtime is optional; degrade gracefully
        await _close_audio_servers(app)
        _logger.warning(
            "Audio runtime disabled", extra={"reason": "startup_error"}, exc_info=exc
        )


def _prefetch_prompts(prompt_client: PromptPort) -> None:
    """Resolve every prompt once so startup fails closed and the cache is warm."""
    versions = {
        prompt.value: prompt_client.resolve(prompt).version for prompt in Prompt
    }
    _logger.info(
        "Prompts loaded",
        extra={"prompt_selector": prompt_client.selector, "prompt_versions": versions},
    )


# ── Lifespan ─────────────────────────────────────────────────


@asynccontextmanager
async def create_lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """Composition root lifespan. Uses Container for DI."""
    container = app.state.container
    settings = container.settings
    app.state.audio_ready = False
    await asyncio.to_thread(_prefetch_prompts, container.prompt_client)

    if settings.audio.disabled:
        yield
        return

    try:
        app.state.controller = container.audio_controller

        async def on_transcript(segment: TranscriptSegment) -> None:
            await app.state.session_manager.add_segment(segment)
            app.state.transcript_broadcaster.publish(segment)

        try:
            app.state.stt = container.build_stt_service(on_transcript=on_transcript)
        except STTError:
            _logger.warning("Desktop recording unavailable", exc_info=True)
        else:
            await _start_audio_runtime(app=app, settings=settings)

        yield
    finally:
        await _shutdown_services(app)
