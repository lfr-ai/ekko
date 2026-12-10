"""Chat client implementing ChatPort through LiteLLM."""

from __future__ import annotations

import contextlib
import functools
import time
from typing import TYPE_CHECKING, Protocol, Self, final

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
import litellm
import litellm.types.llms.openai
import litellm.types.utils
import openai
from pydantic import BaseModel, ValidationError

from ekko.config.enums import ChatProvider
from ekko.core.exceptions import LLMError
from ekko.core.types import MaxTokens, Temperature
from ekko.infrastructure.helpers.retry import api_retry

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from pydantic import SecretStr

    from ekko.core.ports.external.metrics_port import MetricsPort
    from ekko.core.types import ModelDeploymentName
    from ekko.infrastructure.clients.chat_router import ChatRouter

litellm.suppress_debug_info = True

_DEFAULT_MAX_TOKENS = MaxTokens(1024)
_DEFAULT_TEMPERATURE = Temperature(0.0)
_LLM_TIMEOUT_SECONDS = 30
_COGNITIVE_SERVICES_SCOPE = "https://cognitiveservices.azure.com/.default"

_MESSAGE_ROLE_SYSTEM = "system"
_MESSAGE_ROLE_USER = "user"

_PROVIDER_PREFIXES = {
    ChatProvider.AZURE_OPENAI: "azure",
    ChatProvider.OPENAI: "openai",
    ChatProvider.ANTHROPIC: "anthropic",
    ChatProvider.COHERE: "cohere",
    ChatProvider.GOOGLE: "gemini",
}

_AZURE_PROVIDER_NAMES = frozenset({"azure", ChatProvider.AZURE_OPENAI.value})

_LITELLM_ERRORS = (
    openai.OpenAIError,
    litellm.exceptions.BudgetExceededError,
)


# LiteLLM provider arguments; Azure keyless auth passes a token callable.
type ProviderKwargs = dict[str, str | Callable[[], str]]


class _ChatProviderConfig(Protocol):
    """Provider settings needed to build LiteLLM model arguments."""

    provider: ChatProvider
    azure_openai_endpoint: str | None
    azure_openai_version: str
    azure_openai_key: SecretStr | None
    openai_api_key: SecretStr | None
    litellm_api_key: SecretStr | None
    litellm_api_base: str | None
    litellm_api_version: str | None


def _build_model_name(
    *, model: ModelDeploymentName, settings: _ChatProviderConfig
) -> str:
    if "/" in model:
        return model

    provider_prefix = _PROVIDER_PREFIXES.get(settings.provider)
    if provider_prefix is None:
        return model
    return f"{provider_prefix}/{model}"


def _extract_provider_prefix(model: ModelDeploymentName) -> str | None:
    provider_prefix, separator, _ = model.partition("/")
    return provider_prefix if separator else None


@functools.cache
def _azure_ad_token_provider() -> Callable[[], str]:
    # One credential per process: it caches and refreshes Entra ID tokens.
    return get_bearer_token_provider(
        DefaultAzureCredential(), _COGNITIVE_SERVICES_SCOPE
    )


def _azure_kwargs(settings: _ChatProviderConfig) -> ProviderKwargs:
    """Azure OpenAI arguments: the API key when set, otherwise keyless Entra ID auth."""
    kwargs: ProviderKwargs = {"api_version": settings.azure_openai_version}
    if settings.azure_openai_endpoint:
        kwargs["api_base"] = settings.azure_openai_endpoint
    if settings.azure_openai_key:
        kwargs["api_key"] = settings.azure_openai_key.get_secret_value()
    else:
        kwargs["azure_ad_token_provider"] = _azure_ad_token_provider()
    return kwargs


def _litellm_kwargs(
    settings: _ChatProviderConfig,
    *,
    fallback_api_key: SecretStr | None,
) -> ProviderKwargs:
    kwargs: ProviderKwargs = {}
    api_key = settings.litellm_api_key or fallback_api_key
    if api_key:
        kwargs["api_key"] = api_key.get_secret_value()
    if settings.litellm_api_base:
        kwargs["api_base"] = settings.litellm_api_base
    if settings.litellm_api_version:
        kwargs["api_version"] = settings.litellm_api_version
    return kwargs


def _build_provider_kwargs(
    *,
    model: ModelDeploymentName,
    settings: _ChatProviderConfig,
) -> ProviderKwargs:
    provider_name = _extract_provider_prefix(model) or settings.provider.value
    if provider_name in _AZURE_PROVIDER_NAMES:
        return _azure_kwargs(settings)

    # A LiteLLM key, when set, takes precedence over the OpenAI key.
    is_openai = provider_name == ChatProvider.OPENAI.value
    fallback_api_key = settings.openai_api_key if is_openai else None
    return _litellm_kwargs(settings, fallback_api_key=fallback_api_key)


def _build_messages(*, system_prompt: str, user_prompt: str) -> list[dict[str, str]]:
    return [
        {"role": _MESSAGE_ROLE_SYSTEM, "content": system_prompt},
        {"role": _MESSAGE_ROLE_USER, "content": user_prompt},
    ]


def _require_model_response(response: object) -> litellm.ModelResponse:
    # LiteLLM types completion results as a stream/response union even when stream=False.
    if isinstance(response, litellm.ModelResponse):
        return response
    msg = "LLM returned a stream for a non-streaming request."
    raise LLMError(msg)


def _extract_content(response: litellm.ModelResponse) -> str:
    if not response.choices:
        msg = "LLM returned no choices in response."
        raise LLMError(msg)

    content = response.choices[0].message.content
    if not isinstance(content, str) or not content:
        msg = "LLM response message has no content."
        raise LLMError(msg)

    return content


@final
class ChatClient:
    """Provider-agnostic chat adapter with optional fallback routing."""

    def __init__(
        self,
        *,
        settings: _ChatProviderConfig,
        router: ChatRouter | None = None,
        metrics_port: MetricsPort | None = None,
        track_costs: bool = False,
    ):
        """Initialize client dependencies.

        Args:
            settings (_ChatProviderConfig): Typed chat provider settings view.
            router (ChatRouter | None): Cached LiteLLM Router for the configured default model.
            metrics_port (MetricsPort | None): Provider-neutral request telemetry port.
            track_costs (bool): Record token usage and estimated cost through the metrics port.
        """
        self._settings = settings
        self._router = router
        self._metrics_port = metrics_port
        self._track_costs = track_costs

    @classmethod
    def from_config(
        cls,
        config: _ChatProviderConfig,
        *,
        router: ChatRouter | None = None,
        metrics_port: MetricsPort | None = None,
    ) -> Self:
        """Build the adapter from typed configuration and composed ports.

        Cost tracking defaults to False when created from config.
        """
        return cls(settings=config, router=router, metrics_port=metrics_port)

    def chat(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: ModelDeploymentName,
        max_completion_tokens: MaxTokens = _DEFAULT_MAX_TOKENS,
        temperature: Temperature = _DEFAULT_TEMPERATURE,
    ) -> str:
        """Complete a chat prompt synchronously."""
        with self._observe("chat"):
            response = self._complete(
                model_name=_build_model_name(model=model, settings=self._settings),
                messages=_build_messages(
                    system_prompt=system_prompt, user_prompt=user_prompt
                ),
                max_completion_tokens=max_completion_tokens,
                temperature=temperature,
                provider_kwargs=_build_provider_kwargs(
                    model=model, settings=self._settings
                ),
            )
            self._record_usage(operation="chat", response=response)
            return _extract_content(response)

    def _complete(
        self,
        *,
        model_name: str,
        messages: list[dict[str, str]],
        max_completion_tokens: MaxTokens,
        temperature: Temperature,
        provider_kwargs: ProviderKwargs,
    ) -> litellm.ModelResponse:
        if self._router is not None and self._router.should_route(model_name):
            response = self._router.router.completion(
                model=model_name,
                messages=messages,
                stream=False,
                timeout=_LLM_TIMEOUT_SECONDS,
                max_tokens=int(max_completion_tokens),
                temperature=float(temperature),
            )
            return _require_model_response(response)

        return self._complete_direct(
            model_name=model_name,
            messages=messages,
            max_completion_tokens=max_completion_tokens,
            temperature=temperature,
            provider_kwargs=provider_kwargs,
        )

    @api_retry
    def _complete_direct(
        self,
        *,
        model_name: str,
        messages: list[dict[str, str]],
        max_completion_tokens: MaxTokens,
        temperature: Temperature,
        provider_kwargs: ProviderKwargs,
    ) -> litellm.ModelResponse:
        response = litellm.completion(
            model=model_name,
            messages=messages,
            stream=False,
            timeout=_LLM_TIMEOUT_SECONDS,
            num_retries=0,
            max_tokens=int(max_completion_tokens),
            temperature=float(temperature),
            **provider_kwargs,
        )
        return _require_model_response(response)

    async def achat(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: ModelDeploymentName,
        max_completion_tokens: MaxTokens = _DEFAULT_MAX_TOKENS,
        temperature: Temperature = _DEFAULT_TEMPERATURE,
    ) -> str:
        """Complete a chat prompt asynchronously."""
        with self._observe("achat"):
            response = await self._acomplete(
                model_name=_build_model_name(model=model, settings=self._settings),
                messages=_build_messages(
                    system_prompt=system_prompt, user_prompt=user_prompt
                ),
                max_completion_tokens=max_completion_tokens,
                temperature=temperature,
                provider_kwargs=_build_provider_kwargs(
                    model=model, settings=self._settings
                ),
            )
            self._record_usage(operation="achat", response=response)
            return _extract_content(response)

    async def achat_structured[T: BaseModel](
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: ModelDeploymentName,
        response_model: type[T],
        max_completion_tokens: MaxTokens = _DEFAULT_MAX_TOKENS,
        temperature: Temperature = _DEFAULT_TEMPERATURE,
    ) -> T:
        """Complete a chat prompt into a validated response model."""
        with self._observe("achat_structured"):
            response = await self._acomplete(
                model_name=_build_model_name(model=model, settings=self._settings),
                messages=_build_messages(
                    system_prompt=system_prompt, user_prompt=user_prompt
                ),
                max_completion_tokens=max_completion_tokens,
                temperature=temperature,
                provider_kwargs=_build_provider_kwargs(
                    model=model, settings=self._settings
                ),
                response_format=response_model,
            )
            try:
                result = response_model.model_validate_json(_extract_content(response))
            except ValidationError as exc:
                msg = f"LLM response does not match {response_model.__name__}."
                raise LLMError(msg) from exc
            self._record_usage(operation="achat_structured", response=response)
            return result

    @contextlib.contextmanager
    def _observe(self, operation: str) -> Iterator[None]:
        """Time one provider call, translate LiteLLM errors, and record the outcome."""
        start = time.perf_counter()
        succeeded = False
        try:
            yield
            succeeded = True
        except _LITELLM_ERRORS as exc:
            msg = "LLM provider request failed."
            raise LLMError(msg) from exc
        finally:
            self._record_outcome(
                operation=operation,
                duration_seconds=time.perf_counter() - start,
                succeeded=succeeded,
            )

    async def _acomplete(
        self,
        *,
        model_name: str,
        messages: list[dict[str, str]],
        max_completion_tokens: MaxTokens,
        temperature: Temperature,
        provider_kwargs: ProviderKwargs,
        response_format: type[BaseModel] | None = None,
    ) -> litellm.ModelResponse:
        if self._router is not None and self._router.should_route(model_name):
            router_messages: list[litellm.types.llms.openai.AllMessageValues] = [
                {"role": "system", "content": messages[0]["content"]},
                {"role": "user", "content": messages[1]["content"]},
            ]
            return await self._router.router.acompletion(
                model=model_name,
                messages=router_messages,
                stream=False,
                timeout=_LLM_TIMEOUT_SECONDS,
                max_tokens=int(max_completion_tokens),
                temperature=float(temperature),
                response_format=response_format,
            )

        return await self._acomplete_direct(
            model_name=model_name,
            messages=messages,
            max_completion_tokens=max_completion_tokens,
            temperature=temperature,
            provider_kwargs=provider_kwargs,
            response_format=response_format,
        )

    @api_retry
    async def _acomplete_direct(
        self,
        *,
        model_name: str,
        messages: list[dict[str, str]],
        max_completion_tokens: MaxTokens,
        temperature: Temperature,
        provider_kwargs: ProviderKwargs,
        response_format: type[BaseModel] | None,
    ) -> litellm.ModelResponse:
        response = await litellm.acompletion(
            model=model_name,
            messages=messages,
            stream=False,
            timeout=_LLM_TIMEOUT_SECONDS,
            num_retries=0,
            max_tokens=int(max_completion_tokens),
            temperature=float(temperature),
            response_format=response_format,
            **provider_kwargs,
        )
        return _require_model_response(response)

    def _record_outcome(
        self,
        *,
        operation: str,
        duration_seconds: float,
        succeeded: bool,
    ) -> None:
        if self._metrics_port is None:
            return

        if succeeded:
            self._metrics_port.record_request_success(
                operation=operation,
                duration_seconds=duration_seconds,
            )
        else:
            self._metrics_port.record_request_failure(
                operation=operation,
                duration_seconds=duration_seconds,
            )

    def _record_usage(
        self,
        *,
        operation: str,
        response: litellm.ModelResponse,
    ) -> None:
        if not self._track_costs or self._metrics_port is None:
            return

        usage: object = getattr(response, "usage", None)
        if not isinstance(usage, litellm.types.utils.Usage):
            return

        self._metrics_port.record_token_usage(
            operation=operation,
            input_tokens=usage.prompt_tokens or 0,
            output_tokens=usage.completion_tokens or 0,
        )
        cost = litellm.completion_cost(response)
        if cost > 0:
            self._metrics_port.record_cost(operation=operation, cost_usd=cost)
