"""Speech-to-text adapter factory.

Prefers Azure Speech and falls back to a stub when the SDK or credentials are
missing, so tests and local development run without Azure.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Protocol

from ekko.infrastructure.stt.azure_speech_stt import (
    AZURE_SPEECH_AVAILABLE,
    AzureSpeechSTT,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from pydantic import SecretStr

    from ekko.core.ports import STTPort
    from ekko.core.value_objects import TranscriptSegment


class _STTConfig(Protocol):
    """Configuration fields required by the STT factory."""

    key: SecretStr | None
    region: str
    language: str


_logger = logging.getLogger(__name__)


class _StubSTT:
    """``STTPort`` stub that discards audio when no transcriber is configured."""

    async def start(self) -> None:
        """Start the stub (no-op)."""
        _logger.info("Stub speech-to-text started")

    async def stop(self) -> None:
        """Stop the stub (no-op)."""
        _logger.info("Stub speech-to-text stopped")

    async def ensure_queue(self, queue_name: str) -> None:
        """Accept an audio source name without creating a recognizer."""
        _logger.debug(
            "Stub speech-to-text source accepted", extra={"queue_name": queue_name}
        )

    async def accept_bytes(self, queue_name: str, data: bytes) -> None:
        """Discard audio bytes because no transcriber is configured.

        Args:
            queue_name (str): Audio source identifier.
            data (bytes): Raw audio bytes.
        """
        del queue_name, data


def create_azure_speech_stt(
    settings: _STTConfig,
    *,
    on_transcript: Callable[[TranscriptSegment], object] | None = None,
) -> STTPort:
    """Create the Azure Speech adapter, or a stub when Azure is unavailable.

    Args:
        settings (_STTConfig): Speech settings with Azure credentials.
        on_transcript (Callable[[TranscriptSegment], object] | None): Optional
            callback invoked for each final transcript.

    Returns:
        STTPort: Azure Speech adapter or stub.
    """
    if not AZURE_SPEECH_AVAILABLE:
        reason = "azure-cognitiveservices-speech not installed"
    elif settings.key is None:
        reason = "EKKO_SPEECH__KEY not set"
    else:
        _logger.info(
            "Creating Azure speech-to-text service",
            extra={"region": settings.region, "language": settings.language},
        )
        return AzureSpeechSTT(settings=settings, on_transcript=on_transcript)

    _logger.warning("Stub speech-to-text initialized", extra={"reason": reason})
    return _StubSTT()
