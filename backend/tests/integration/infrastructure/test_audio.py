"""Integration tests for audio streamer controller."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

if TYPE_CHECKING:
    from ekko.config.base import AppConfig

pytestmark = pytest.mark.integration


@pytest.mark.asyncio
async def test_audio_controller_start_stop(
    integration_settings: AppConfig,
) -> None:
    """Test starting and stopping the audio controller."""
    from ekko.infrastructure.audio_streamer.audio_streamer_controller import (
        AudioStreamerController,
    )

    with (
        patch.object(
            AudioStreamerController, "_launch_subprocess", new_callable=AsyncMock
        ) as mock_launch,
        patch.object(
            AudioStreamerController, "_probe_device_names", new_callable=AsyncMock
        ) as mock_probe,
        patch.object(
            AudioStreamerController, "_wait_for_ipc_ready", new_callable=AsyncMock
        ),
    ):
        # Mock subprocess
        mock_process = MagicMock()
        mock_process.returncode = None
        mock_process.wait = AsyncMock()
        mock_process.terminate = MagicMock()
        mock_process.kill = MagicMock()
        mock_launch.return_value = mock_process

        # Mock device names
        mock_probe.return_value = {
            "sys_name": "test_system",
            "mic_name": "test_mic",
        }

        with patch.object(
            AudioStreamerController, "send_command", new_callable=AsyncMock
        ) as mock_send:
            controller = AudioStreamerController(integration_settings)

            await controller.start()
            assert controller.subprocess is not None
            assert controller.previous_device_names is not None

            await controller.stop()
            mock_send.assert_called_once()


@pytest.mark.asyncio
async def test_audio_controller_start_failure_cleans_up(
    integration_settings: AppConfig,
) -> None:
    """Test that start cleans up subprocess on IPC failure."""
    from ekko.infrastructure.audio_streamer.audio_streamer_controller import (
        AudioStreamerController,
    )

    with (
        patch.object(
            AudioStreamerController, "_launch_subprocess", new_callable=AsyncMock
        ) as mock_launch,
        patch.object(
            AudioStreamerController, "_probe_device_names", new_callable=AsyncMock
        ) as mock_probe,
        patch.object(
            AudioStreamerController, "_wait_for_ipc_ready", new_callable=AsyncMock
        ) as mock_ready,
    ):
        # Mock subprocess
        mock_process = MagicMock()
        mock_process.returncode = None
        mock_process.wait = AsyncMock()
        mock_process.terminate = MagicMock()
        mock_process.kill = MagicMock()
        mock_launch.return_value = mock_process

        # Mock device probe success
        mock_probe.return_value = {
            "sys_name": "test_system",
            "mic_name": "test_mic",
        }

        # Mock IPC ready failure
        mock_ready.side_effect = OSError("IPC failed")

        controller = AudioStreamerController(integration_settings)

        with pytest.raises(OSError, match="IPC failed"):
            await controller.start()

        # Verify cleanup happened
        mock_process.terminate.assert_called_once()
        mock_process.wait.assert_awaited_once()


@pytest.mark.asyncio
async def test_audio_controller_device_check_with_change(
    integration_settings: AppConfig,
) -> None:
    """Test device check when devices have changed."""
    from ekko.infrastructure.audio_streamer.audio_streamer_controller import (
        AudioStreamerController,
    )

    with (
        patch.object(
            AudioStreamerController, "_probe_device_names", new_callable=AsyncMock
        ) as mock_probe,
        patch.object(AudioStreamerController, "stop", new_callable=AsyncMock),
        patch.object(
            AudioStreamerController, "_launch_subprocess", new_callable=AsyncMock
        ) as mock_launch,
        patch.object(
            AudioStreamerController, "_wait_for_ipc_ready", new_callable=AsyncMock
        ) as mock_ready,
    ):
        # Mock original process
        old_process = MagicMock()
        old_process.returncode = None
        old_process.wait = AsyncMock()

        # Mock new process
        new_process = MagicMock()
        new_process.returncode = None
        mock_launch.return_value = new_process

        # Device probe returns changed devices
        mock_probe.return_value = {
            "sys_name": "new_system",
            "mic_name": "new_mic",
        }

        controller = AudioStreamerController(integration_settings)
        controller.subprocess = old_process
        controller.previous_device_names = {
            "sys_name": "old_system",
            "mic_name": "old_mic",
        }

        # Check devices (should restart due to change)
        await controller.device_check()

        assert controller.subprocess is new_process
        assert controller.previous_device_names == {
            "sys_name": "new_system",
            "mic_name": "new_mic",
        }
        mock_ready.assert_awaited_once()


@pytest.mark.asyncio
async def test_audio_controller_device_check_no_change(
    integration_settings: AppConfig,
) -> None:
    """Test device check when devices haven't changed."""
    from ekko.infrastructure.audio_streamer.audio_streamer_controller import (
        AudioStreamerController,
    )

    with patch.object(
        AudioStreamerController, "_probe_device_names", new_callable=AsyncMock
    ) as mock_probe:
        # Mock device names (same on both calls)
        mock_probe.return_value = {
            "sys_name": "test_system",
            "mic_name": "test_mic",
        }

        original_process = MagicMock()
        original_process.returncode = None

        controller = AudioStreamerController(integration_settings)
        controller.subprocess = original_process
        controller.previous_device_names = {
            "sys_name": "test_system",
            "mic_name": "test_mic",
        }

        # Check devices (should not restart)
        await controller.device_check()

        assert controller.subprocess is original_process
