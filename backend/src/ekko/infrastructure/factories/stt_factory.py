"""Speech-to-text adapter construction that fails closed when unavailable."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Protocol

from ekko.core.exceptions import STTError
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


def create_azure_speech_stt(
    settings: _STTConfig,
    *,
    on_transcript: Callable[[TranscriptSegment], object] | None = None,
) -> STTPort:
    """Create the Azure Speech adapter, rejecting missing SDK or credentials.

    Args:
        settings (_STTConfig): Speech settings with Azure credentials.
        on_transcript (Callable[[TranscriptSegment], object] | None): Optional
            callback invoked for each final transcript.

    Returns:
        STTPort: Configured Azure Speech adapter.

    Raises:
        STTError: If recognition cannot be configured.
    """
    if not AZURE_SPEECH_AVAILABLE:
        reason = "azure-cognitiveservices-speech not installed"
    elif settings.key is None:
        reason = "EKKO_SPEECH__KEY not set"
    elif not settings.region:
        reason = "EKKO_SPEECH__REGION not set"
    else:
        _logger.info(
            "Creating Azure speech-to-text service",
            extra={"region": settings.region, "language": settings.language},
        )
        return AzureSpeechSTT(settings=settings, on_transcript=on_transcript)

    _logger.warning("Speech-to-text unavailable", extra={"reason": reason})
    raise STTError(reason)
