"""TCP server that streams audio data from the subprocess to connected clients."""

from __future__ import annotations

import asyncio
import logging
from typing import Protocol

from ekko.config.base import get_config
from ekko.core.enums import StreamCommand, StreamReply
from ekko.infrastructure.audio_streamer.audio_streamer import AudioStreamer
from ekko.infrastructure.audio_streamer.audio_streamer_controller import (
    FRAMES_PER_BUFFER,
    MAX_IPC_MESSAGE_BYTES,
)

_logger = logging.getLogger(__name__)

_SYSTEM_AUDIO_PORT_OFFSET = 1
_MICROPHONE_AUDIO_PORT_OFFSET = 2


class _AudioStream(Protocol):
    """Structural protocol for a PyAudio-style audio stream."""

    def read(self, num_frames: int) -> bytes: ...


async def _audio_send_loop(
    audio_streamer: AudioStreamer,
    stream: _AudioStream,
    writer_sock: asyncio.StreamWriter,
    *,
    label: str,
) -> None:
    """Stream audio frames from a PyAudio stream to a TCP socket."""
    try:
        while audio_streamer.sending and audio_streamer.running:
            data = await asyncio.to_thread(stream.read, FRAMES_PER_BUFFER)
            if not data:
                break
            writer_sock.write(data)
            await writer_sock.drain()
    except Exception as exc:  # noqa: BLE001  # send loop logs and exits on any stream error
        _logger.debug(
            "Audio send loop error", extra={"label": label, "error": str(exc)}
        )
    finally:
        writer_sock.close()
        await writer_sock.wait_closed()


def _needs_sender(task: asyncio.Task[None] | None) -> bool:
    """Check whether a send loop is missing or has finished."""
    return task is None or task.done()


async def _connect_sender(
    audio_streamer: AudioStreamer,
    stream: _AudioStream | None,
    *,
    port_offset: int,
    label: str,
) -> asyncio.Task[None] | None:
    """Open the TCP connection for one audio source and start its send loop."""
    if stream is None:
        _logger.warning("Audio stream not initialized", extra={"label": label})
        return None
    settings = audio_streamer.settings
    try:
        _, writer = await asyncio.open_connection(
            settings.server.host, settings.audio.streamer_tcp_port + port_offset
        )
    except Exception:
        _logger.exception("Failed to connect audio sender", extra={"label": label})
        return None
    return asyncio.create_task(
        _audio_send_loop(audio_streamer, stream, writer, label=label)
    )


async def _start_audio_sending(audio_streamer: AudioStreamer) -> None:
    """Connect to the main app's audio servers and start sending frames."""
    if _needs_sender(audio_streamer.sys_sending_task):
        audio_streamer.sys_sending_task = await _connect_sender(
            audio_streamer,
            audio_streamer.stream_sys,
            port_offset=_SYSTEM_AUDIO_PORT_OFFSET,
            label="sys",
        )
    if _needs_sender(audio_streamer.mic_sending_task):
        audio_streamer.mic_sending_task = await _connect_sender(
            audio_streamer,
            audio_streamer.stream_mic,
            port_offset=_MICROPHONE_AUDIO_PORT_OFFSET,
            label="mic",
        )


async def _run_command(
    command: str, audio_streamer: AudioStreamer, stop_event: asyncio.Event
) -> StreamReply:
    """Apply one IPC command and build its reply."""
    match command:
        case StreamCommand.START_STREAM:
            audio_streamer.start_stream()
            await _start_audio_sending(audio_streamer)
            return StreamReply.STARTED
        case StreamCommand.PAUSE_STREAM:
            audio_streamer.pause_stream()
            return StreamReply.PAUSED
        case StreamCommand.STOP:
            audio_streamer.pause_stream()
            stop_event.set()
            return StreamReply.STOPPED
        case _:
            return StreamReply.UNKNOWN_COMMAND


async def _reply(writer: asyncio.StreamWriter, message: StreamReply) -> None:
    """Send one reply and close the IPC connection."""
    writer.write(message.encode())
    await writer.drain()
    writer.close()
    await writer.wait_closed()


async def _ipc_handler(
    reader: asyncio.StreamReader,
    writer: asyncio.StreamWriter,
    audio_streamer: AudioStreamer,
    stop_event: asyncio.Event,
) -> None:
    """Handle incoming TCP commands and stream audio back to the main app."""
    try:
        data = await reader.read(MAX_IPC_MESSAGE_BYTES)
        if not data:
            await _reply(writer, StreamReply.NO_DATA)
            return
        command = data.decode().strip()
        await _reply(writer, await _run_command(command, audio_streamer, stop_event))
    except Exception:
        _logger.exception("IPC handler error")
        try:
            await _reply(writer, StreamReply.ERROR)
        except Exception as exc:  # noqa: BLE001  # best-effort error reply on a failed writer
            _logger.debug("Failed to close IPC writer", extra={"error": str(exc)})


async def main() -> None:
    """Run the TCP IPC server and audio streamer."""
    stop_event = asyncio.Event()
    settings = get_config()
    audio_streamer = AudioStreamer(settings)
    await audio_streamer.start()  # Initialize audio streams (no output yet)

    server = await asyncio.start_server(
        lambda r, w: _ipc_handler(r, w, audio_streamer, stop_event),
        host=settings.server.host,
        port=settings.audio.streamer_tcp_port,
    )
    _logger.info(
        "IPC server started",
        extra={"host": settings.server.host, "port": settings.audio.streamer_tcp_port},
    )

    try:
        async with server:
            await stop_event.wait()
    finally:
        await audio_streamer.stop()
        _logger.info("IPC server shutting down")


if __name__ == "__main__":
    asyncio.run(main())
