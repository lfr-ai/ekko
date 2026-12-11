"""Retry policy for LLM provider calls.

``api_retry`` retries transient network and LiteLLM provider failures with
exponential backoff sized for rate limits. Exhausted retries re-raise the last
exception; the chat adapter translates it to the provider-neutral ``LLMError``.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Final

import httpx
import litellm
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

type _Retry[R] = Callable[[Callable[..., R]], Callable[..., R]]

_MAX_ATTEMPTS = 3
_BACKOFF_MULTIPLIER = 2
_BACKOFF_MIN_SECONDS = 4
_BACKOFF_MAX_SECONDS = 30

_TRANSIENT_HTTP_ERRORS = (
    ConnectionError,
    TimeoutError,
    httpx.ConnectError,
    httpx.ConnectTimeout,
    httpx.ReadTimeout,
    httpx.WriteTimeout,
    httpx.PoolTimeout,
)

# LiteLLM normalizes provider exceptions; these are the transient ones worth retrying.
_TRANSIENT_LITELLM_ERRORS = (
    litellm.APIError,
    litellm.APIConnectionError,
    litellm.InternalServerError,
    litellm.RateLimitError,
    litellm.ServiceUnavailableError,
    litellm.Timeout,
)

api_retry: Final[_Retry] = retry(
    stop=stop_after_attempt(_MAX_ATTEMPTS),
    wait=wait_exponential(
        multiplier=_BACKOFF_MULTIPLIER,
        min=_BACKOFF_MIN_SECONDS,
        max=_BACKOFF_MAX_SECONDS,
    ),
    retry=retry_if_exception_type(_TRANSIENT_HTTP_ERRORS + _TRANSIENT_LITELLM_ERRORS),
    reraise=True,
)
