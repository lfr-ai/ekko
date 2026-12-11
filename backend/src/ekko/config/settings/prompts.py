"""Prompt source and selection settings (``EKKO_PROMPTS__*``)."""

from pydantic import NonNegativeInt, PositiveInt

from ekko.config.enums import PromptSource
from ekko.config.settings._shared import NestedSettings

# Langfuse SDK defaults: https://langfuse.com/docs/prompt-management/features/caching
_DEFAULT_CACHE_TTL_SECONDS = 60
_DEFAULT_FETCH_TIMEOUT_SECONDS = 5


class PromptSettings(NestedSettings):
    """Prompt backend and the selector used to resolve managed prompts.

    Langfuse prompts resolve by exactly one selector: ``version`` when set,
    otherwise ``label``.
    """

    source: PromptSource = PromptSource.FILESYSTEM
    label: str = "production"
    version: PositiveInt | None = None
    cache_ttl_seconds: NonNegativeInt = _DEFAULT_CACHE_TTL_SECONDS
    fetch_timeout_seconds: PositiveInt = _DEFAULT_FETCH_TIMEOUT_SECONDS
