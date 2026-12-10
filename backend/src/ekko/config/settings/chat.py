"""Chat provider and credential settings (``EKKO_CHAT__*``)."""

from pydantic import SecretStr

from ekko.config.enums import ChatModel, ChatProvider
from ekko.config.settings._shared import NestedSettings

_AZURE_OPENAI_API_VERSION = "2025-02-01-preview"


class ChatSettings(NestedSettings):
    """Chat provider credentials and model routing."""

    provider: ChatProvider = ChatProvider.OPENAI
    default_deployment: str = ChatModel.GPT_4O_MINI
    fallback_deployments: list[str] | None = None

    openai_api_key: SecretStr | None = None

    azure_openai_endpoint: str | None = None
    azure_openai_key: SecretStr | None = None
    azure_openai_version: str = _AZURE_OPENAI_API_VERSION

    litellm_api_key: SecretStr | None = None
    litellm_api_base: str | None = None
    litellm_api_version: str | None = None
