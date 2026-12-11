"""Controller for managing the audio streamer subprocess lifecycle."""

from __future__ import annotations

import asyncio
import builtins
import json
import logging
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
_STREAMER_TCP_SERVER_MODULE_PATH = (
    "ekko.infrastructure.audio_streamer.audio_streamer_tcp_server"
)
_WAIT_TIMEOUT_SECONDS = 2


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
        """Launch the audio-streamer TCP server subprocess."""
        return await asyncio.create_subprocess_exec(
            sys.executable, "-m", _STREAMER_TCP_SERVER_MODULE_PATH
        )

    async def _get_device_names(self) -> dict[str, str]:
        """Detect system and microphone device names for change checking."""
        code = (
            "import json\n"
            "import pyaudiowpatch as pyaudio\n"
            "pa = getattr(pyaudio, 'Pyaudio', None) or pyaudio.PyAudio()\n"
            "sys_name = pa.get_default_wasapi_loopback().get('name','loopback_default')\n"
            "mic_name = pa.get_default_input_device_info().get('name','mic_default')\n"
            "pa.terminate()\n"
            "print(json.dumps({'sys_name': sys_name,'mic_name': mic_name}))"
        )
        # Fixed argv list without a shell, so no injection surface.
        result = await asyncio.to_thread(
            subprocess.run,
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            check=False,
        )

        if result.returncode != 0 or not result.stdout:
            _logger.debug(
                "Device probe failed",
                extra={
                    "return_code": result.returncode,
                    "stderr": (result.stderr or "").strip(),
                },
            )
            return {"sys_name": "loopback_default", "mic_name": "mic_default"}

        try:
            device_names = json.loads(result.stdout)
        except json.JSONDecodeError:
            _logger.debug(
                "Device probe returned invalid JSON", extra={"stdout": result.stdout}
            )
            return {"sys_name": "loopback_default", "mic_name": "mic_default"}

        _logger.debug(
            "Device probe completed",
            extra={
                "sys_name": device_names.get("sys_name"),
                "mic_name": device_names.get("mic_name"),
            },
        )
        return device_names

    async def start(self) -> None:
        """Start audio streamer subprocess."""
        self.previous_device_names = await self._get_device_names()
        self.subprocess = await self._launch_subprocess()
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
            except builtins.TimeoutError:
                self.subprocess.terminate()
                try:
                    await asyncio.wait_for(
                        self.subprocess.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                    )
                except builtins.TimeoutError:
                    self.subprocess.kill()
                    await self.subprocess.wait()
            AUDIO_STREAMS_ACTIVE.add(-1)

    async def device_check(self) -> None:
        """Restart subprocess if system/mic devices have changed."""
        current_device_names = await self._get_device_names()
        if current_device_names != self.previous_device_names:
            await self.stop()
            self.subprocess = await self._launch_subprocess()
            self.previous_device_names = current_device_names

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
