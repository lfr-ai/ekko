"""Azure Cognitive Services Speech-to-Text adapter.

This module provides a streaming STT service using Azure Speech Services SDK
with continuous recognition for real-time transcription.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from functools import partial
import logging
from typing import TYPE_CHECKING, Final, Protocol

from ekko.core.enums import AudioQueueName
from ekko.core.exceptions import ConfigurationError, STTError
from ekko.core.value_objects import SOURCE_MICROPHONE, SOURCE_SYSTEM, TranscriptSegment

if TYPE_CHECKING:
    from collections.abc import Callable

    from pydantic import SecretStr

try:
    import azure.cognitiveservices.speech as speechsdk

    AZURE_SPEECH_AVAILABLE: Final[bool] = True
except ImportError:  # pragma: no cover - native SDK wheel unavailable on this platform
    AZURE_SPEECH_AVAILABLE: Final[bool] = False


class _AzureSpeechConfig(Protocol):
    """Configuration fields required by Azure speech recognition."""

    key: SecretStr | None
    region: str
    language: str


_logger = logging.getLogger(__name__)

# Azure Speech offsets and durations are expressed in 100-nanosecond ticks.
_TICKS_PER_SECOND = 10_000_000


def _ticks_to_seconds(ticks: int) -> float:
    return ticks / _TICKS_PER_SECOND


def _source_name(*, queue_name: str) -> str:
    if queue_name == AudioQueueName.SYSTEM:
        return SOURCE_SYSTEM
    if queue_name == AudioQueueName.MICROPHONE:
        return SOURCE_MICROPHONE
    return queue_name


class AzureSpeechSTT:
    """Azure Cognitive Services streaming STT service.

    Provides real-time continuous speech recognition with low latency using
    Azure Speech Services. Each audio queue gets its own recognizer instance
    with dedicated push audio input stream.

    **Architecture:**
    - Implements the ``STTPort`` protocol from core.ports
    - Zero outward dependencies (infrastructure layer)
    - Uses asyncio for concurrency, azure.cognitiveservices.speech for recognition

    **Usage:**
    ::

        stt = AzureSpeechSTT(settings=config, on_transcript=callback)
        await stt.start()
        await stt.ensure_queue("mic")
        await stt.accept_bytes("mic", audio_chunk)
        # ... continuous recognition happens in background
        await stt.stop()

    **Configuration:**
    Requires EKKO_SPEECH__KEY and EKKO_SPEECH__REGION.

    **Audio Format:**
    - Sample rate: 16 kHz (Azure recommendation for speech)
    - Channels: Mono (Azure requires mono)
    - Sample width: 16-bit PCM
    - If source audio is different, must be converted before passing to ``accept_bytes``

    **Performance:**
    - Latency: ~300ms from speech to recognized text
    - Interim results: Partial transcriptions available (recognizing event)
    - Continuous recognition: Automatic endpointing and segmentation

    **Error Handling:**
    - Missing credentials: Raises ConfigurationError on start()
    - Network failures: Logged, recognition continues when connection restored
    - SDK errors: Logged via error callbacks
    """

    _SAMPLE_RATE_HZ = 16000
    _CHANNELS = 1
    _BITS_PER_SAMPLE = 16

    def __init__(
        self,
        *,
        settings: _AzureSpeechConfig,
        on_transcript: Callable[[TranscriptSegment], object] | None = None,
        output_queue: asyncio.Queue[TranscriptSegment] | None = None,
        emit_interim: bool = False,
    ):
        """Initialize Azure Speech STT service.

        Args:
            settings (_AzureSpeechConfig): Application configuration with Azure credentials.
            on_transcript (Callable[[TranscriptSegment], object] | None): Optional
                callback invoked on each recognized transcript; sync or async.
            output_queue (asyncio.Queue[TranscriptSegment] | None): Optional asyncio
                queue to push transcripts into.
            emit_interim (bool): If True, emit partial recognitions (recognizing event).
                If False, emit only final recognitions (recognized event).

        Raises:
            STTError: If Azure Speech SDK is not installed.
        """
        if not AZURE_SPEECH_AVAILABLE:
            msg = "azure-cognitiveservices-speech is not installed. Install with: uv add azure-cognitiveservices-speech"
            raise STTError(msg)

        self._settings: Final = settings
        self._on_transcript: Final = on_transcript
        self._output_queue: Final = output_queue
        self._emit_interim: Final = emit_interim

        self._recognizers: dict[str, speechsdk.SpeechRecognizer] = {}
        self._push_streams: dict[str, speechsdk.audio.PushAudioInputStream] = {}
        self._emission_tasks: set[asyncio.Task[None]] = set()
        self._started_at: datetime | None = None
        self._event_loop: asyncio.AbstractEventLoop | None = None
        self._running: bool = False
        self._lock: Final = asyncio.Lock()

    async def start(self) -> None:
        """Initialize Azure Speech config; raise ``ConfigurationError`` if credentials are missing.

        Validates credentials and prepares for recognition. Does not start
        recognizers immediately — those are created per-queue in ``ensure_queue``.
        """
        if self._settings.key is None:
            msg = "EKKO_SPEECH__KEY environment variable is required for Azure STT"
            raise ConfigurationError(msg)

        if not self._settings.region:
            msg = "EKKO_SPEECH__REGION environment variable is required for Azure STT"
            raise ConfigurationError(msg)

        _logger.info(
            "Starting Azure speech-to-text",
            extra={
                "region": self._settings.region,
                "language": self._settings.language,
            },
        )

        async with self._lock:
            self._event_loop = asyncio.get_running_loop()
            self._started_at = datetime.now(UTC)
            self._running = True

        _logger.info("Azure speech-to-text started")

    async def stop(self) -> None:
        """Stop all recognizers and clean up resources."""
        _logger.info("Stopping Azure speech-to-text")

        async with self._lock:
            self._running = False
            await self._close_recognizers()

        emission_tasks = tuple(self._emission_tasks)
        for task in emission_tasks:
            task.cancel()
        await asyncio.gather(*emission_tasks, return_exceptions=True)
        self._emission_tasks.clear()
        self._event_loop = None
        self._started_at = None

        _logger.info("Azure speech-to-text stopped")

    async def _close_recognizers(self) -> None:
        """Stop every recognizer and close its push stream, logging individual failures."""
        for queue_name, recognizer in self._recognizers.items():
            try:
                await asyncio.to_thread(recognizer.stop_continuous_recognition)
            except Exception:
                _logger.exception(
                    "Failed to stop recognizer", extra={"queue_name": queue_name}
                )

        for queue_name, push_stream in self._push_streams.items():
            try:
                push_stream.close()
            except Exception:
                _logger.exception(
                    "Failed to close audio stream", extra={"queue_name": queue_name}
                )

        self._recognizers.clear()
        self._push_streams.clear()

    async def ensure_queue(self, queue_name: str) -> None:
        """Ensure a recognizer for the audio queue; raise ``STTError`` if the service is not started.

        Creates a dedicated Azure Speech recognizer with push audio stream
        for the given queue if one doesn't exist. Starts continuous recognition.
        """
        key = self._settings.key
        if not self._running or key is None:
            msg = "STT service not started. Call start() first."
            raise STTError(msg)

        async with self._lock:
            if queue_name in self._recognizers:
                return

            _logger.info("Creating recognizer", extra={"queue_name": queue_name})

            speech_config = await asyncio.to_thread(
                speechsdk.SpeechConfig,
                subscription=key.get_secret_value(),
                region=self._settings.region,
            )
            speech_config.speech_recognition_language = self._settings.language

            push_stream = speechsdk.audio.PushAudioInputStream(
                stream_format=speechsdk.audio.AudioStreamFormat(
                    samples_per_second=self._SAMPLE_RATE_HZ,
                    bits_per_sample=self._BITS_PER_SAMPLE,
                    channels=self._CHANNELS,
                )
            )
            recognizer = speechsdk.SpeechRecognizer(
                speech_config=speech_config,
                audio_config=speechsdk.audio.AudioConfig(stream=push_stream),
            )

            recognizer.recognized.connect(partial(self._on_recognized, queue_name))
            recognizer.recognizing.connect(partial(self._on_recognizing, queue_name))
            recognizer.canceled.connect(partial(self._on_canceled, queue_name))
            recognizer.session_stopped.connect(
                partial(self._on_session_stopped, queue_name)
            )
            self._recognizers[queue_name] = recognizer
            self._push_streams[queue_name] = push_stream
            await asyncio.to_thread(recognizer.start_continuous_recognition)

            _logger.info("Recognizer started", extra={"queue_name": queue_name})

    def _on_recognized(
        self, queue_name: str, evt: speechsdk.SpeechRecognitionEventArgs
    ) -> None:
        """Emit final recognized speech; SDK callback thread."""
        result = evt.result
        if result.reason == speechsdk.ResultReason.RecognizedSpeech:
            self._emit_segment(queue_name=queue_name, result=result)
        elif result.reason == speechsdk.ResultReason.NoMatch:
            _logger.debug("No speech recognized", extra={"queue_name": queue_name})

    def _on_recognizing(
        self, queue_name: str, evt: speechsdk.SpeechRecognitionEventArgs
    ) -> None:
        """Emit interim (partial) recognition when enabled; SDK callback thread."""
        if self._emit_interim and evt.result.text:
            self._emit_segment(queue_name=queue_name, result=evt.result)

    def _on_canceled(
        self, queue_name: str, evt: speechsdk.SpeechRecognitionCanceledEventArgs
    ) -> None:
        """Log recognition cancellation; SDK callback thread."""
        details = evt.cancellation_details
        _logger.warning(
            "Recognition canceled",
            extra={
                "queue_name": queue_name,
                "reason": str(details.reason),
                "error_details": details.error_details,
            },
        )

    def _on_session_stopped(
        self, queue_name: str, _evt: speechsdk.SessionEventArgs
    ) -> None:
        """Log session stop; SDK callback thread."""
        _logger.info("Recognition session stopped", extra={"queue_name": queue_name})

    def _emit_segment(
        self, *, queue_name: str, result: speechsdk.SpeechRecognitionResult
    ) -> None:
        """Map an Azure recognition result onto a transcript segment and emit it."""
        self._schedule_emit_transcript(
            transcript=TranscriptSegment(
                text=result.text,
                start_seconds=_ticks_to_seconds(result.offset),
                end_seconds=_ticks_to_seconds(result.offset + result.duration),
                source=_source_name(queue_name=queue_name),
                timestamp=self._transcript_timestamp(offset_ticks=result.offset),
            )
        )

    async def accept_bytes(self, queue_name: str, data: bytes) -> None:
        """Push raw audio bytes into the recognizer for the given queue.

        Audio must be 16 kHz, mono, 16-bit PCM. If source audio is different
        format, it must be converted before calling this method.

        Args:
            queue_name (str): Audio source identifier.
            data (bytes): Raw PCM audio bytes.

        Raises:
            STTError: If queue doesn't exist (call ensure_queue first).
        """
        push_stream = self._push_streams.get(queue_name)
        if push_stream is None:
            msg = f"No recognizer for queue '{queue_name}'. Call ensure_queue() first."
            raise STTError(msg)

        # Non-blocking: the SDK buffers internally.
        try:
            push_stream.write(data)
        except Exception:
            _logger.exception(
                "Failed to push audio to recognizer", extra={"queue_name": queue_name}
            )

    def _transcript_timestamp(self, *, offset_ticks: int) -> datetime:
        """Resolve transcript time relative to recognition startup."""
        started_at = self._started_at or datetime.now(UTC)
        return started_at + timedelta(seconds=_ticks_to_seconds(offset_ticks))

    def _schedule_emit_transcript(self, *, transcript: TranscriptSegment) -> None:
        """Schedule asynchronous transcript emission and surface task exceptions."""
        event_loop = self._event_loop
        if not self._running or event_loop is None or event_loop.is_closed():
            return
        event_loop.call_soon_threadsafe(self._create_emission_task, transcript)

    def _create_emission_task(self, transcript: TranscriptSegment) -> None:
        """Create and retain an emission task on the service event loop."""
        if not self._running:
            return
        task = asyncio.create_task(self._emit_transcript(transcript))
        self._emission_tasks.add(task)
        task.add_done_callback(self._finish_emission_task)

    def _finish_emission_task(self, task: asyncio.Task[None]) -> None:
        """Release a completed emission task and observe unexpected failures."""
        self._emission_tasks.discard(task)
        if not task.cancelled() and (error := task.exception()) is not None:
            _logger.error(
                "Transcript emission task failed", extra={"error": str(error)}
            )

    async def _emit_transcript(self, transcript: TranscriptSegment) -> None:
        """Emit a transcript to the callback and/or output queue."""
        if self._on_transcript is not None:
            try:
                result = self._on_transcript(transcript)
                if asyncio.iscoroutine(result):
                    await result
            except Exception:
                _logger.exception("Transcript callback error")

        if self._output_queue is not None:
            try:
                await self._output_queue.put(transcript)
            except Exception:
                _logger.exception("Transcript queue error")
