"""Langfuse project credentials (``EKKO_LANGFUSE__*``)."""

from pydantic import SecretStr

from ekko.config.settings._shared import NestedSettings


class LangfuseSettings(NestedSettings):
    """Langfuse API key pair and region or self-hosted base URL."""

    public_key: str | None = None
    secret_key: SecretStr | None = None
    base_url: str = "https://cloud.langfuse.com"
