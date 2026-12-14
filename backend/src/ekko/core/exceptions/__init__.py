"""Core domain exceptions.

Every EKKO error derives from ``EKKOError``; concrete errors are ``@final`` so
the presentation layer maps each one to exactly one client-facing detail.
"""

from typing import final


class EKKOError(Exception):
    """Base exception for all EKKO domain errors."""


@final
class ConfigurationError(EKKOError):
    """Invalid or missing application configuration."""


@final
class AudioDeviceError(EKKOError):
    """Audio device cannot be found or initialized."""


@final
class STTError(EKKOError):
    """Speech-to-text processing failure."""


@final
class LLMError(EKKOError):
    """LLM request failure."""


@final
class PromptError(EKKOError):
    """Prompt template cannot be resolved from its source."""


@final
class PIIPolicyViolationError(EKKOError):
    """Text fails the mandatory PII policy check before an LLM call."""
