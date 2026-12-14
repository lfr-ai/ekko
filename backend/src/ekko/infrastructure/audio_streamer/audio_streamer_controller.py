"""Controller for managing the audio streamer subprocess lifecycle."""

from __future__ import annotations

import asyncio
import json
import logging
import os
from pathlib import Path
import subprocess
import sys
from typing import TYPE_CHECKING, Final, Protocol

from ekko.core.enums import StreamCommand
from ekko.infrastructure.telemetry.instruments import AUDIO_STREAMS_ACTIVE

if TYPE_CHECKING:
    from asyncio.subprocess import Process


_logger = logging.getLogger(__name__)

# Frames per audio read, shared by the capture subprocess and the in-app receivers.
# Lives here (not in audio_streamer.py) so the app can import it without pyaudiowpatch.
FRAMES_PER_BUFFER: Final[int] = 1024
# Upper bound for one IPC command or reply exchanged with the streamer subprocess.
MAX_IPC_MESSAGE_BYTES: Final[int] = 100
_WAIT_TIMEOUT_SECONDS = 2
_IPC_READY_TIMEOUT_SECONDS = 5
_IPC_READY_PROBE_DELAY_SECONDS = 0.1
_DEVICE_PROBE_TIMEOUT_SECONDS = 10
AUDIO_SERVER_COMMAND = "audio-server"
DEVICE_PROBE_COMMAND = "device-probe"


def _process_command(command: str) -> list[str]:
    """Use Python module execution in source and direct dispatch when frozen."""
    prefix = (
        [sys.executable]
        if getattr(sys, "frozen", False)
        else [sys.executable, "-m", "ekko.cli.run_app"]
    )
    return [*prefix, command]


def _process_environment() -> dict[str, str]:
    """Make source children importable without changing dotenv discovery's cwd."""
    environment = os.environ.copy()
    if not getattr(sys, "frozen", False):
        source = str(Path(__file__).resolve().parents[3])
        existing = environment.get("PYTHONPATH")
        environment["PYTHONPATH"] = (
            os.pathsep.join((source, existing)) if existing else source
        )
    return environment


def _parse_device_names(output: str | bytes) -> dict[str, str]:
    try:
        names: object = json.loads(output)
    except json.JSONDecodeError as exc:
        msg = "device probe returned invalid JSON"
        raise OSError(msg) from exc
    if isinstance(names, dict):
        system = names.get("sys_name")
        microphone = names.get("mic_name")
        if isinstance(system, str) and isinstance(microphone, str):
            return {"sys_name": system, "mic_name": microphone}
    msg = "device probe returned invalid device names"
    raise OSError(msg)


class _AudioConfig(Protocol):
    @property
    def streamer_tcp_port(self) -> int: ...


class _ServerConfig(Protocol):
    @property
    def host(self) -> str: ...


class _AudioStreamerControllerConfig(Protocol):
    """Configuration required by the audio streamer controller."""

    @property
    def audio(self) -> _AudioConfig: ...
    @property
    def server(self) -> _ServerConfig: ...


class AudioStreamerController:
    """Controller for audio streamer subprocess."""

    def __init__(self, settings: _AudioStreamerControllerConfig):
        """Prepare a controller with no running subprocess.

        Args:
            settings (_AudioStreamerControllerConfig): Audio streamer connection settings.
        """
        self.settings = settings
        self.subprocess: Process | None = None
        self.previous_device_names: dict[str, str] | None = None

    async def _launch_subprocess(self) -> Process:
        """Launch the audio-streamer TCP server subprocess.

        Uses internal CLI dispatch (audio-server command) so the executable
        works as a frozen PyInstaller app without -m or -c flags.
        """
        return await asyncio.create_subprocess_exec(
            *_process_command(AUDIO_SERVER_COMMAND), env=_process_environment()
        )

    async def _probe_device_names(self) -> dict[str, str]:
        """Detect system and microphone device names for change checking.

        Uses internal CLI dispatch (device-probe command) for PyInstaller
        compatibility, raising OSError if detection fails (no fallback).
        """
        try:
            result = await asyncio.to_thread(
                subprocess.run,
                _process_command(DEVICE_PROBE_COMMAND),
                capture_output=True,
                text=True,
                check=False,
                timeout=_DEVICE_PROBE_TIMEOUT_SECONDS,
                env=_process_environment(),
            )
        except subprocess.TimeoutExpired as exc:
            msg = "device probe timed out"
            raise OSError(msg) from exc

        if result.returncode != 0:
            _logger.debug(
                "Device probe failed",
                extra={
                    "return_code": result.returncode,
                    "stderr": (result.stderr or "").strip(),
                },
            )
            msg = "device probe failed"
            raise OSError(msg)

        if not result.stdout:
            msg = "device probe returned empty output"
            raise OSError(msg)

        device_names = _parse_device_names(result.stdout)

        _logger.debug(
            "Device probe completed",
            extra={
                "sys_name": device_names["sys_name"],
                "mic_name": device_names["mic_name"],
            },
        )
        return device_names

    async def _wait_for_ipc_ready(self) -> None:
        """Wait for the subprocess IPC server to be ready to accept commands.

        Probes the TCP socket until it responds or timeout expires.
        Raises OSError if subprocess fails to become ready.
        """
        loop = asyncio.get_running_loop()
        deadline = loop.time() + _IPC_READY_TIMEOUT_SECONDS

        while loop.time() < deadline:
            if self.subprocess is not None and self.subprocess.returncode is not None:
                msg = "audio streamer exited before IPC became ready"
                raise OSError(msg)
            try:
                _, writer = await asyncio.wait_for(
                    asyncio.open_connection(
                        self.settings.server.host,
                        self.settings.audio.streamer_tcp_port,
                    ),
                    timeout=_WAIT_TIMEOUT_SECONDS,
                )
                writer.close()
                await writer.wait_closed()
            except TimeoutError, OSError:
                await asyncio.sleep(_IPC_READY_PROBE_DELAY_SECONDS)
            else:
                return

        msg = "audio streamer subprocess IPC server did not become ready"
        raise OSError(msg)

    async def start(self) -> None:
        """Start audio streamer subprocess.

        Raises OSError if device probe fails or subprocess IPC does not become ready.
        """
        self.previous_device_names = await self._probe_device_names()
        self.subprocess = await self._launch_subprocess()
        try:
            await self._wait_for_ipc_ready()
        except OSError:
            if self.subprocess and self.subprocess.returncode is None:
                self.subprocess.terminate()
                try:
                    await asyncio.wait_for(
                        self.subprocess.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                    )
                except TimeoutError:
                    self.subprocess.kill()
                    await self.subprocess.wait()
            raise
        AUDIO_STREAMS_ACTIVE.add(1)

    async def stop(self) -> None:
        """Stop the audio streamer subprocess."""
        if self.subprocess and self.subprocess.returncode is None:
            try:
                await self.send_command(StreamCommand.STOP)
            except Exception as exc:  # noqa: BLE001 - best-effort stop before force-terminate
                _logger.debug("Failed to send stop command", extra={"error": str(exc)})
            try:
                await asyncio.wait_for(
                    self.subprocess.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                )
            except TimeoutError:
                self.subprocess.terminate()
                try:
                    await asyncio.wait_for(
                        self.subprocess.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                    )
                except TimeoutError:
                    self.subprocess.kill()
                    await self.subprocess.wait()
            AUDIO_STREAMS_ACTIVE.add(-1)

    async def device_check(self) -> None:
        """Restart subprocess if system/mic devices have changed."""
        current_device_names = await self._probe_device_names()
        process_exited = (
            self.subprocess is None or self.subprocess.returncode is not None
        )
        if process_exited or current_device_names != self.previous_device_names:
            await self.stop()
            await self.start()

    async def send_command(self, cmd: StreamCommand) -> str:
        """Send a command to the audio-streamer subprocess via TCP."""
        reader, writer = await asyncio.open_connection(
            self.settings.server.host, self.settings.audio.streamer_tcp_port
        )
        try:
            writer.write(cmd.encode())
            await writer.drain()
            response = await reader.read(MAX_IPC_MESSAGE_BYTES)
            return response.decode().strip()
        finally:
            writer.close()
            await writer.wait_closed()
