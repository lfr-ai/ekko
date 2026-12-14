"""Tests for audio streamer controller."""

import asyncio
import os
from pathlib import Path
from unittest.mock import ANY, AsyncMock, MagicMock, patch

import pytest

from ekko.config.base import AppConfig
from ekko.config.settings.audio import AudioSettings
from ekko.config.settings.server import ServerSettings
from ekko.infrastructure.audio_streamer.audio_streamer_controller import (
    AudioStreamerController,
)


def test_send_command_tcp() -> None:
    """Send command over TCP."""
    settings = AppConfig(
        _env_file=None,
    ).model_copy(
        update={
            "server": ServerSettings(host="127.0.0.1"),
            "audio": AudioSettings(streamer_tcp_port=56000),
        }
    )

    async def handler(
        reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        data = await reader.read(100)
        # echo back with acknowledgement
        writer.write(b"ACK:" + data)
        await writer.drain()
        writer.close()
        await writer.wait_closed()

    async def run_test() -> None:
        server = await asyncio.start_server(
            handler, settings.server.host, settings.audio.streamer_tcp_port
        )
        controller = AudioStreamerController(settings)
        try:
            result = await controller.send_command("ping")
            assert result == "ACK:ping"
        finally:
            server.close()
            await server.wait_closed()

    asyncio.run(run_test())


@pytest.mark.asyncio
async def test_send_command_when_drain_fails_closes_writer() -> None:
    """TCP writer is closed and awaited when command transmission fails."""
    settings = AppConfig(_env_file=None).model_copy(
        update={
            "server": ServerSettings(host="127.0.0.1"),
            "audio": AudioSettings(streamer_tcp_port=56000),
        }
    )
    reader = AsyncMock()
    writer = MagicMock()
    writer.drain = AsyncMock(side_effect=ConnectionError("connection lost"))
    writer.wait_closed = AsyncMock()

    with patch(
        "ekko.infrastructure.audio_streamer.audio_streamer_controller.asyncio.open_connection",
        new=AsyncMock(return_value=(reader, writer)),
    ):
        controller = AudioStreamerController(settings)

        with pytest.raises(ConnectionError, match="connection lost"):
            await controller.send_command("ping")

    writer.close.assert_called_once_with()
    writer.wait_closed.assert_awaited_once_with()


@pytest.mark.asyncio
@pytest.mark.parametrize("frozen", [False, True])
async def test_launch_subprocess_uses_internal_cli_dispatch(
    frozen: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Source and frozen launchers both reach the internal audio-server mode."""
    import sys

    monkeypatch.setattr(sys, "frozen", frozen, raising=False)
    monkeypatch.setenv("PYTHONPATH", str(Path.cwd() / "extra-imports"))
    settings = AppConfig(_env_file=None).model_copy(
        update={
            "server": ServerSettings(host="127.0.0.1"),
            "audio": AudioSettings(streamer_tcp_port=56000),
        }
    )

    with patch(
        "ekko.infrastructure.audio_streamer.audio_streamer_controller.asyncio.create_subprocess_exec"
    ) as mock_exec:
        mock_process = MagicMock()
        mock_exec.return_value = mock_process

        controller = AudioStreamerController(settings)
        result = await controller._launch_subprocess()

        prefix = (
            [sys.executable] if frozen else [sys.executable, "-m", "ekko.cli.run_app"]
        )
        mock_exec.assert_called_once_with(*prefix, "audio-server", env=ANY)
        environment = mock_exec.call_args.kwargs["env"]
        expected_paths = [str(Path.cwd() / "extra-imports")]
        if not frozen:
            expected_paths.insert(0, str(Path.cwd() / "src"))
        assert environment["PYTHONPATH"].split(os.pathsep) == expected_paths
        assert result is mock_process


@pytest.mark.asyncio
async def test_probe_device_names_uses_internal_cli_dispatch() -> None:
    """Device probe uses internal CLI dispatch (device-probe arg)."""
    settings = AppConfig(_env_file=None).model_copy(
        update={
            "server": ServerSettings(host="127.0.0.1"),
            "audio": AudioSettings(streamer_tcp_port=56000),
        }
    )

    with patch(
        "ekko.infrastructure.audio_streamer.audio_streamer_controller.subprocess.run"
    ) as mock_run:
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = '{"sys_name": "test_sys", "mic_name": "test_mic"}'
        mock_result.stderr = ""
        mock_run.return_value = mock_result

        controller = AudioStreamerController(settings)
        device_names = await controller._probe_device_names()

        import sys

        mock_run.assert_called_once_with(
            [sys.executable, "-m", "ekko.cli.run_app", "device-probe"],
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
            env=ANY,
        )
        assert device_names == {"sys_name": "test_sys", "mic_name": "test_mic"}


@pytest.mark.asyncio
async def test_probe_device_names_raises_on_failure() -> None:
    """Device probe raises OSError on failure (no fallback)."""
    settings = AppConfig(_env_file=None).model_copy(
        update={
            "server": ServerSettings(host="127.0.0.1"),
            "audio": AudioSettings(streamer_tcp_port=56000),
        }
    )

    with patch(
        "ekko.infrastructure.audio_streamer.audio_streamer_controller.subprocess.run"
    ) as mock_run:
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = ""
        mock_result.stderr = "Device error"
        mock_run.return_value = mock_result

        controller = AudioStreamerController(settings)

        with pytest.raises(OSError, match="device probe failed"):
            await controller._probe_device_names()


@pytest.mark.asyncio
async def test_probe_device_names_raises_on_invalid_json() -> None:
    """Device probe raises OSError on invalid JSON (no fallback)."""
    settings = AppConfig(_env_file=None).model_copy(
        update={
            "server": ServerSettings(host="127.0.0.1"),
            "audio": AudioSettings(streamer_tcp_port=56000),
        }
    )

    with patch(
        "ekko.infrastructure.audio_streamer.audio_streamer_controller.subprocess.run"
    ) as mock_run:
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "invalid json"
        mock_result.stderr = ""
        mock_run.return_value = mock_result

        controller = AudioStreamerController(settings)

        with pytest.raises(OSError, match="invalid JSON"):
            await controller._probe_device_names()


@pytest.mark.asyncio
async def test_wait_for_ipc_ready_succeeds() -> None:
    """IPC ready wait succeeds when socket becomes available."""
    settings = AppConfig(_env_file=None).model_copy(
        update={
            "server": ServerSettings(host="127.0.0.1"),
            "audio": AudioSettings(streamer_tcp_port=56000),
        }
    )

    async def run_test() -> None:
        # Start a listener to simulate IPC server readiness
        async def handler(r: object, w: object) -> None:
            pass

        server = await asyncio.start_server(
            handler, settings.server.host, settings.audio.streamer_tcp_port
        )

        controller = AudioStreamerController(settings)
        try:
            await controller._wait_for_ipc_ready()  # Should succeed
        finally:
            server.close()
            await server.wait_closed()

    await run_test()


@pytest.mark.asyncio
async def test_wait_for_ipc_ready_times_out() -> None:
    """IPC ready wait raises OSError on timeout."""
    settings = AppConfig(_env_file=None).model_copy(
        update={
            "server": ServerSettings(host="127.0.0.1"),
            "audio": AudioSettings(streamer_tcp_port=56001),  # Unused port
        }
    )

    controller = AudioStreamerController(settings)

    with pytest.raises(OSError, match="did not become ready"):
        await controller._wait_for_ipc_ready()


@pytest.mark.asyncio
async def test_start_probes_devices_and_waits_for_ipc() -> None:
    """Start probes devices, launches subprocess, and waits for IPC ready."""
    settings = AppConfig(_env_file=None).model_copy(
        update={
            "server": ServerSettings(host="127.0.0.1"),
            "audio": AudioSettings(streamer_tcp_port=56000),
        }
    )

    with (
        patch.object(
            AudioStreamerController, "_probe_device_names", new_callable=AsyncMock
        ) as mock_probe,
        patch.object(
            AudioStreamerController, "_launch_subprocess", new_callable=AsyncMock
        ) as mock_launch,
        patch.object(
            AudioStreamerController, "_wait_for_ipc_ready", new_callable=AsyncMock
        ) as mock_ready,
    ):
        mock_probe.return_value = {"sys_name": "test", "mic_name": "test"}
        mock_process = MagicMock()
        mock_launch.return_value = mock_process

        controller = AudioStreamerController(settings)
        await controller.start()

        mock_probe.assert_awaited_once()
        mock_launch.assert_awaited_once()
        mock_ready.assert_awaited_once()
        assert controller.subprocess is mock_process
        assert controller.previous_device_names == {
            "sys_name": "test",
            "mic_name": "test",
        }


@pytest.mark.asyncio
async def test_start_cleans_up_subprocess_on_ipc_failure() -> None:
    """Start terminates subprocess if IPC ready check fails."""
    settings = AppConfig(_env_file=None).model_copy(
        update={
            "server": ServerSettings(host="127.0.0.1"),
            "audio": AudioSettings(streamer_tcp_port=56000),
        }
    )

    with (
        patch.object(
            AudioStreamerController, "_probe_device_names", new_callable=AsyncMock
        ) as mock_probe,
        patch.object(
            AudioStreamerController, "_launch_subprocess", new_callable=AsyncMock
        ) as mock_launch,
        patch.object(
            AudioStreamerController, "_wait_for_ipc_ready", new_callable=AsyncMock
        ) as mock_ready,
    ):
        mock_probe.return_value = {"sys_name": "test", "mic_name": "test"}
        mock_process = MagicMock()
        mock_process.returncode = None
        mock_process.wait = AsyncMock()
        mock_process.terminate = MagicMock()
        mock_launch.return_value = mock_process
        mock_ready.side_effect = OSError("IPC failed")

        controller = AudioStreamerController(settings)

        with pytest.raises(OSError, match="IPC failed"):
            await controller.start()

        mock_process.terminate.assert_called_once()
        mock_process.wait.assert_awaited_once()


@pytest.mark.asyncio
async def test_device_check_surfaces_probe_failure() -> None:
    """Device loss cannot masquerade as available capture."""
    settings = AppConfig(_env_file=None).model_copy(
        update={
            "server": ServerSettings(host="127.0.0.1"),
            "audio": AudioSettings(streamer_tcp_port=56000),
        }
    )

    with (
        patch.object(
            AudioStreamerController, "_probe_device_names", new_callable=AsyncMock
        ) as mock_probe,
    ):
        mock_probe.side_effect = OSError("probe failed")
        mock_process = MagicMock()

        controller = AudioStreamerController(settings)
        controller.subprocess = mock_process
        controller.previous_device_names = {"sys_name": "test", "mic_name": "test"}

        with pytest.raises(OSError, match="probe failed"):
            await controller.device_check()

        assert controller.subprocess is mock_process  # Unchanged


@pytest.mark.asyncio
async def test_device_check_restarts_on_device_change() -> None:
    """Device check restarts subprocess when devices change."""
    settings = AppConfig(_env_file=None).model_copy(
        update={
            "server": ServerSettings(host="127.0.0.1"),
            "audio": AudioSettings(streamer_tcp_port=56000),
        }
    )

    with (
        patch.object(
            AudioStreamerController, "_probe_device_names", new_callable=AsyncMock
        ) as mock_probe,
        patch.object(
            AudioStreamerController, "stop", new_callable=AsyncMock
        ) as mock_stop,
        patch.object(
            AudioStreamerController, "_launch_subprocess", new_callable=AsyncMock
        ) as mock_launch,
        patch.object(
            AudioStreamerController, "_wait_for_ipc_ready", new_callable=AsyncMock
        ) as mock_ready,
    ):
        mock_probe.return_value = {"sys_name": "new", "mic_name": "new"}
        new_process = MagicMock()
        mock_launch.return_value = new_process

        controller = AudioStreamerController(settings)
        controller.subprocess = MagicMock()
        controller.subprocess.returncode = None
        controller.previous_device_names = {"sys_name": "old", "mic_name": "old"}

        await controller.device_check()

        mock_stop.assert_awaited_once()
        mock_ready.assert_awaited_once()
        assert controller.subprocess is new_process
        assert controller.previous_device_names == {
            "sys_name": "new",
            "mic_name": "new",
        }


@pytest.mark.asyncio
async def test_device_check_no_restart_on_no_change() -> None:
    """Device check does not restart if devices are unchanged."""
    settings = AppConfig(_env_file=None).model_copy(
        update={
            "server": ServerSettings(host="127.0.0.1"),
            "audio": AudioSettings(streamer_tcp_port=56000),
        }
    )

    with patch.object(
        AudioStreamerController, "_probe_device_names", new_callable=AsyncMock
    ) as mock_probe:
        mock_probe.return_value = {"sys_name": "test", "mic_name": "test"}
        original_process = MagicMock()
        original_process.returncode = None

        controller = AudioStreamerController(settings)
        controller.subprocess = original_process
        controller.previous_device_names = {"sys_name": "test", "mic_name": "test"}

        await controller.device_check()

        assert controller.subprocess is original_process
