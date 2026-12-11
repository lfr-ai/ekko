"""Application configuration sourced from ``EKKO_`` environment variables.

One ``AppConfig`` serves every environment: deployments (containers, Azure
Container Apps) inject values as environment variables, and local runs may use
the repository ``.env``/``.env.local`` files. Nested facets use ``__``, for
example ``EKKO_SERVER__PORT=8080``.
"""

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Self

from pydantic import Field, model_validator

from ekko.config.enums import (
    Environment,
    LogFormat,
    LogLevel,
    PIIPolicyProfile,
    PromptSource,
)
from ekko.config.settings import (
    AudioSettings,
    ChatSettings,
    LangfuseSettings,
    PromptSettings,
    ServerSettings,
    SpeechSettings,
)
from ekko.config.settings._shared import DEFAULT_LOGS_DIR, ConfiguredSettings


class AppConfig(ConfiguredSettings):
    """Complete application configuration."""

    environment: Environment = Environment.LOCAL
    log_level: LogLevel = LogLevel.INFO
    log_format: LogFormat = LogFormat.TEXT
    log_to_file: bool = True
    logs_dir: Path = DEFAULT_LOGS_DIR
    pii_policy_profile: PIIPolicyProfile = PIIPolicyProfile.STANDARD
    # Standard Azure variable (no EKKO_ prefix); enables Application Insights export.
    applicationinsights_connection_string: Annotated[
        str | None,
        Field(validation_alias="APPLICATIONINSIGHTS_CONNECTION_STRING"),
    ] = None

    server: ServerSettings = ServerSettings()
    chat: ChatSettings = ChatSettings()
    speech: SpeechSettings = SpeechSettings()
    audio: AudioSettings = AudioSettings()
    prompts: PromptSettings = PromptSettings()
    langfuse: LangfuseSettings = LangfuseSettings()

    @model_validator(mode="after")
    def _require_langfuse_credentials(self) -> Self:
        uses_langfuse = self.prompts.source is PromptSource.LANGFUSE
        has_credentials = (
            self.langfuse.public_key is not None
            and self.langfuse.secret_key is not None
        )
        if uses_langfuse and not has_credentials:
            msg = "EKKO_PROMPTS__SOURCE=langfuse requires EKKO_LANGFUSE__PUBLIC_KEY and EKKO_LANGFUSE__SECRET_KEY."
            raise ValueError(msg)
        return self


@lru_cache(maxsize=1)
def get_config() -> AppConfig:
    """Process-wide validated ``AppConfig``, loaded once."""
    return AppConfig()
