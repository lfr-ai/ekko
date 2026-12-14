"""Tests for audio streamer task and resource ownership."""

import asyncio
from unittest.mock import MagicMock, patch

import pytest

from ekko.config.base import AppConfig

pytest.importorskip(
    "pyaudiowpatch", reason="pyaudiowpatch is a Windows-only dependency"
)

from ekko.infrastructure.audio_streamer.audio_streamer import AudioStreamer


@pytest.mark.unit
@pytest.mark.asyncio
async def test_stop_cancels_and_awaits_owned_sender_tasks() -> None:
    """Stopping the streamer deterministically finishes its active sender."""
    settings = AppConfig(_env_file=None)
    streamer = AudioStreamer(settings)
    stream = MagicMock()
    stream.read.side_effect = lambda _frames: b"audio"
    streamer.stream_sys = stream
    streamer.p = MagicMock()
    streamer.running = True
    task = asyncio.create_task(asyncio.Event().wait())
    streamer.sys_sending_task = task
    await asyncio.sleep(0)

    await streamer.stop()

    assert task.done()
    assert streamer.sys_sending_task is None


@pytest.mark.unit
@pytest.mark.asyncio
async def test_capture_devices_remain_stopped_until_recording_starts() -> None:
    """Idle startup opens devices without capturing or accumulating stale audio."""
    device = {
        "name": "Test input",
        "maxInputChannels": 2,
        "defaultSampleRate": 48000.0,
        "index": 1,
    }
    with patch(
        "ekko.infrastructure.audio_streamer.audio_streamer.pyaudio.PyAudio"
    ) as audio_factory:
        audio = audio_factory.return_value
        audio.get_default_wasapi_loopback.return_value = device
        audio.get_default_input_device_info.return_value = device
        streamer = AudioStreamer(AppConfig(_env_file=None))

        await streamer.start()

        assert audio.open.call_count == 2
        assert all(call.kwargs["start"] is False for call in audio.open.call_args_list)
        audio.open.return_value.start_stream.assert_not_called()
        streamer.start_stream()
        assert audio.open.return_value.start_stream.call_count == 2
        await streamer.stop()


@pytest.mark.unit
@pytest.mark.asyncio
async def test_pause_awaits_sender_flush_before_stopping_capture() -> None:
    """Pause acknowledgement includes the final converted samples, not cancellation."""
    streamer = AudioStreamer(AppConfig(_env_file=None))
    stream = MagicMock()
    streamer.stream_sys = stream
    flushed = asyncio.Event()

    async def finish_sender() -> None:
        await flushed.wait()
        stream.stop_stream.assert_not_called()

    sender = asyncio.create_task(finish_sender())
    streamer.sys_sending_task = sender
    streamer.sending = True
    pause = asyncio.create_task(streamer.pause_stream())
    await asyncio.sleep(0)
    assert streamer.sending is False
    assert not pause.done()

    flushed.set()
    await pause

    assert not sender.cancelled()
    stream.stop_stream.assert_called_once_with()


@pytest.mark.unit
def test_controller_initialization_does_not_construct_audio_streamer() -> None:
    """The subprocess controller does not initialize unused audio hardware state."""
    with patch(
        "ekko.infrastructure.audio_streamer.audio_streamer.AudioStreamer",
        side_effect=AssertionError("unexpected audio hardware construction"),
    ) as streamer_cls:
        from ekko.infrastructure.audio_streamer.audio_streamer_controller import (
            AudioStreamerController,
        )

        AudioStreamerController(AppConfig(_env_file=None))

    assert not streamer_cls.called
