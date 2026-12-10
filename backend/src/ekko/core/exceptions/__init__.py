"""Core domain exceptions.

Every Ekko error derives from ``EkkoError``; concrete errors are ``@final`` so
the presentation layer maps each one to exactly one client-facing detail.
"""

from typing import final


class EkkoError(Exception):
    """Base exception for all Ekko domain errors."""


@final
class ConfigurationError(EkkoError):
    """Invalid or missing application configuration."""


@final
class AudioDeviceError(EkkoError):
    """Audio device cannot be found or initialized."""


@final
class STTError(EkkoError):
    """Speech-to-text processing failure."""


@final
class LLMError(EkkoError):
    """LLM request failure."""


@final
class PromptError(EkkoError):
    """Prompt template cannot be resolved from its source."""


@final
class PIIPolicyViolationError(EkkoError):
    """Text fails the mandatory PII policy check before an LLM call."""
