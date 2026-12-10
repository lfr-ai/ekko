"""Langfuse prompt client for managed, versioned prompt templates.

Prompts resolve by exactly one selector (a pinned ``version`` or a ``label``) and
fail closed: a fetch failure raises ``PromptError`` instead of silently
falling back to another version. The SDK's TTL cache absorbs repeated lookups.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, Protocol, Self, final

import httpx
from langfuse import Langfuse
from langfuse.api import NotFoundError
from langfuse.api.core import ApiError
from langfuse.model import TextPromptClient

from ekko.core.exceptions import PromptError
from ekko.core.value_objects import ResolvedPrompt

if TYPE_CHECKING:
    from collections.abc import Sequence

    from pydantic import SecretStr

    from ekko.core.enums import Prompt

LATEST_LABEL: Final[str] = "latest"
_FETCH_ERRORS = (ApiError, httpx.HTTPError)


class _PromptSelectionConfig(Protocol):
    """Prompt selector fields read by the Langfuse client."""

    @property
    def label(self) -> str: ...

    @property
    def version(self) -> int | None: ...

    @property
    def cache_ttl_seconds(self) -> int: ...

    @property
    def fetch_timeout_seconds(self) -> int: ...


class _LangfuseCredentialsConfig(Protocol):
    """Langfuse connection fields read by the Langfuse client."""

    @property
    def public_key(self) -> str | None: ...

    @property
    def secret_key(self) -> SecretStr | None: ...

    @property
    def base_url(self) -> str: ...


class _LangfusePromptClientConfig(Protocol):
    """Configuration facets required by the Langfuse prompt client."""

    @property
    def prompts(self) -> _PromptSelectionConfig: ...

    @property
    def langfuse(self) -> _LangfuseCredentialsConfig: ...


@final
class LangfusePromptClient:
    """Langfuse implementation of ``PromptPort``."""

    def __init__(
        self,
        *,
        langfuse: Langfuse,
        label: str,
        version: int | None,
        cache_ttl_seconds: int,
        fetch_timeout_seconds: int,
    ):
        """Initialize the client.

        Args:
            langfuse (Langfuse): Configured Langfuse SDK client.
            label (str): Label resolved when no version is pinned.
            version (int | None): Pinned prompt version; overrides ``label``.
            cache_ttl_seconds (int): SDK prompt cache lifetime; ``0`` disables caching.
            fetch_timeout_seconds (int): Timeout for one prompt fetch.
        """
        self._langfuse = langfuse
        self._label = label
        self._version = version
        self._cache_ttl_seconds = cache_ttl_seconds
        self._fetch_timeout_seconds = fetch_timeout_seconds

    @classmethod
    def from_config(cls, config: _LangfusePromptClientConfig) -> Self:
        """Create a prompt-management client from the prompt and Langfuse facets, with tracing disabled."""
        credentials = config.langfuse
        secret_key = (
            credentials.secret_key.get_secret_value()
            if credentials.secret_key
            else None
        )
        langfuse = Langfuse(
            public_key=credentials.public_key,
            secret_key=secret_key,
            base_url=credentials.base_url,
            tracing_enabled=False,
        )
        return cls(
            langfuse=langfuse,
            label=config.prompts.label,
            version=config.prompts.version,
            cache_ttl_seconds=config.prompts.cache_ttl_seconds,
            fetch_timeout_seconds=config.prompts.fetch_timeout_seconds,
        )

    @property
    def selector(self) -> str:
        """Human-readable description of the active prompt selector."""
        if self._version is not None:
            return f"langfuse@v{self._version}"
        return f"langfuse@{self._label}"

    def resolve(self, prompt: Prompt) -> ResolvedPrompt:
        """Fetch the selected Langfuse text prompt version; raise ``PromptError`` on failure."""
        try:
            managed = self._langfuse.get_prompt(
                prompt.value,
                version=self._version,
                label=None if self._version is not None else self._label,
                type="text",
                cache_ttl_seconds=self._cache_ttl_seconds,
                fetch_timeout_seconds=self._fetch_timeout_seconds,
            )
        except _FETCH_ERRORS as exc:
            msg = f"Langfuse prompt '{prompt.value}' ({self.selector}) is unavailable."
            raise PromptError(msg) from exc
        if not isinstance(managed, TextPromptClient):
            msg = f"Langfuse prompt '{prompt.value}' must be a text prompt."
            raise PromptError(msg)
        return ResolvedPrompt(
            prompt=prompt, version=str(managed.version), text=managed.prompt
        )

    def publish(
        self,
        *,
        prompt: Prompt,
        text: str,
        labels: Sequence[str],
        commit_message: str | None = None,
    ) -> int:
        """Publish template text as a new version unless it matches the latest one.

        An unchanged template keeps its version and only receives the given labels.

        Args:
            prompt (Prompt): Prompt identifier, used as the Langfuse prompt name.
            text (str): Template text to publish.
            labels (Sequence[str]): Labels to assign, for example ``production``.
            commit_message (str | None): Change note shown in the Langfuse version history.

        Returns:
            int: Langfuse version holding ``text``.

        Raises:
            PromptError: If Langfuse rejects the request.
        """
        try:
            latest = self._fetch_latest(prompt)
            if latest is not None and latest.prompt == text:
                if labels:
                    self._langfuse.update_prompt(
                        name=prompt.value,
                        version=latest.version,
                        new_labels=list(labels),
                    )
                return latest.version
            created = self._langfuse.create_prompt(
                name=prompt.value,
                prompt=text,
                type="text",
                labels=list(labels),
                commit_message=commit_message,
            )
        except _FETCH_ERRORS as exc:
            msg = f"Publishing Langfuse prompt '{prompt.value}' failed."
            raise PromptError(msg) from exc
        return created.version

    def _fetch_latest(self, prompt: Prompt) -> TextPromptClient | None:
        try:
            latest = self._langfuse.get_prompt(
                prompt.value,
                label=LATEST_LABEL,
                type="text",
                cache_ttl_seconds=0,
                fetch_timeout_seconds=self._fetch_timeout_seconds,
            )
        except NotFoundError:
            return None
        return latest if isinstance(latest, TextPromptClient) else None
