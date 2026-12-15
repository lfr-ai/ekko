"""Integration tests for STT factory wiring and fallback behavior."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING
from unittest.mock import MagicMock, patch

from pydantic import SecretStr
import pytest

if TYPE_CHECKING:
    from ekko.config.base import AppConfig

pytestmark = pytest.mark.integration


@pytest.mark.asyncio
async def test_create_azure_speech_stt_when_credentials_missing_then_unavailable(
    integration_settings: AppConfig,
) -> None:
    """Missing credentials cannot silently discard a recorded conversation."""
    from ekko.core.exceptions import STTError
    from ekko.infrastructure.factories.stt_factory import create_azure_speech_stt

    with pytest.raises(STTError, match="KEY"):
        create_azure_speech_stt(settings=integration_settings.speech)


def test_create_azure_speech_stt_when_sdk_unavailable_then_unavailable(
    integration_settings: AppConfig,
) -> None:
    """An unavailable SDK is an explicit dependency failure."""
    from ekko.core.exceptions import STTError
    from ekko.infrastructure.factories.stt_factory import create_azure_speech_stt

    settings_with_key = integration_settings.speech.model_copy(
        update={"key": SecretStr("fake-key")}
    )

    with (
        patch(
            "ekko.infrastructure.factories.stt_factory.AZURE_SPEECH_AVAILABLE", False
        ),
        pytest.raises(STTError, match="not installed"),
    ):
        create_azure_speech_stt(settings=settings_with_key)


def test_create_azure_speech_stt_when_sdk_and_credentials_present_then_returns_real_service(
    integration_settings: AppConfig,
) -> None:
    """Factory should build AzureSpeechSTT when requirements are present."""
    from ekko.infrastructure.factories.stt_factory import create_azure_speech_stt

    settings_with_key = integration_settings.speech.model_copy(
        update={"key": SecretStr("fake-key")}
    )

    with (
        patch("ekko.infrastructure.factories.stt_factory.AZURE_SPEECH_AVAILABLE", True),
        patch("ekko.infrastructure.stt.azure_speech_stt.AZURE_SPEECH_AVAILABLE", True),
    ):
        stt = create_azure_speech_stt(settings=settings_with_key)

    assert stt.__class__.__name__ == "AzureSpeechSTT"


@pytest.mark.asyncio
async def test_azure_speech_stt_stop_drains_outstanding_transcript_callbacks(
    integration_settings: AppConfig,
) -> None:
    """Stopping Azure STT waits for callback-created emission tasks to finish."""
    from ekko.core.value_objects import TranscriptSegment
    from ekko.infrastructure.stt.azure_speech_stt import AzureSpeechSTT

    callback_started = asyncio.Event()
    callback_release = asyncio.Event()
    callback_finished = asyncio.Event()

    async def blocking_callback(_transcript: TranscriptSegment) -> None:
        callback_started.set()
        await callback_release.wait()
        callback_finished.set()

    settings_with_key = integration_settings.speech.model_copy(
        update={"key": SecretStr("fake-key")}
    )
    with patch("ekko.infrastructure.stt.azure_speech_stt.AZURE_SPEECH_AVAILABLE", True):
        stt = AzureSpeechSTT(
            settings=settings_with_key, on_transcript=blocking_callback
        )

    await stt.start()
    stt._schedule_emit_transcript(
        transcript=TranscriptSegment(
            text="hello",
            source="microphone",
        ),
    )
    await callback_started.wait()

    stop_task = asyncio.create_task(stt.stop())
    await asyncio.sleep(0)
    assert not stop_task.done()
    callback_release.set()
    await asyncio.wait_for(stop_task, timeout=5)

    assert callback_finished.is_set()
    assert stt._emission_tasks == set()


@pytest.mark.asyncio
async def test_stop_preserves_sdk_final_utterance_emitted_after_audio_eof(
    integration_settings: AppConfig,
) -> None:
    """Audio EOF precedes final recognition, which precedes explicit SDK stop."""
    from ekko.core.value_objects import TranscriptSegment
    from ekko.infrastructure.stt.azure_speech_stt import AzureSpeechSTT

    received: list[str] = []
    events: list[str] = []

    async def on_transcript(segment: TranscriptSegment) -> None:
        received.append(segment.text)

    settings = integration_settings.speech.model_copy(
        update={"key": SecretStr("fake-key")}
    )
    with patch("ekko.infrastructure.stt.azure_speech_stt.AZURE_SPEECH_AVAILABLE", True):
        stt = AzureSpeechSTT(settings=settings, on_transcript=on_transcript)
    await stt.start()
    finished = asyncio.Event()
    stt._session_finished["microphone"] = finished

    def close_audio() -> None:
        events.append("audio_eof")
        stt._schedule_emit_transcript(
            transcript=TranscriptSegment(text="Final utterance.", source="microphone")
        )
        finished.set()

    def stop_recognizer() -> None:
        events.append("sdk_stop")

    push_stream = MagicMock()
    push_stream.close.side_effect = close_audio
    recognizer = MagicMock()
    recognizer.stop_continuous_recognition.side_effect = stop_recognizer
    stt._push_streams["microphone"] = push_stream
    stt._recognizers["microphone"] = recognizer

    await stt.stop()

    assert events == ["audio_eof", "sdk_stop"]
    assert received == ["Final utterance."]
