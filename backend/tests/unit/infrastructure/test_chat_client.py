"""Unit tests for the ChatClient (LiteLLM chat port implementation)."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import litellm
from pydantic import SecretStr
import pytest

from ekko.config.enums import ChatProvider
from ekko.config.settings.chat import ChatSettings
from ekko.core.exceptions import LLMError
from ekko.core.types import MaxTokens, Temperature
from ekko.infrastructure.clients.chat import ChatClient


def _response(content: str | None) -> litellm.ModelResponse:
    return litellm.ModelResponse(
        choices=[{"message": {"role": "assistant", "content": content}}],
    )


@pytest.fixture
def openai_settings() -> ChatSettings:
    """Create OpenAI-configured settings."""
    return ChatSettings(
        provider=ChatProvider.OPENAI,
        openai_api_key=SecretStr("test-key"),
    )


@pytest.fixture
def azure_settings() -> ChatSettings:
    """Create Azure OpenAI-configured settings."""
    return ChatSettings(
        provider=ChatProvider.AZURE_OPENAI,
        azure_openai_endpoint="https://test.openai.azure.com/",
        azure_openai_version="2025-02-01-preview",
        azure_openai_key=SecretStr("azure-key"),
    )


class TestChatClientSync:
    """Test synchronous chat method."""

    @pytest.mark.unit
    @patch("ekko.infrastructure.clients.chat.litellm.completion")
    def test_chat_returns_response_text(self, mock_completion, openai_settings) -> None:
        mock_completion.return_value = _response("Hello world")

        client = ChatClient(settings=openai_settings)
        result = client.chat(
            system_prompt="You are helpful.",
            user_prompt="Say hello.",
            model="gpt-4o",
        )

        assert result == "Hello world"
        call_kwargs = mock_completion.call_args.kwargs
        assert call_kwargs["model"] == "openai/gpt-4o"
        assert call_kwargs["messages"] == [
            {"role": "system", "content": "You are helpful."},
            {"role": "user", "content": "Say hello."},
        ]
        assert call_kwargs["api_key"] == "test-key"

    @pytest.mark.unit
    @patch("ekko.infrastructure.clients.chat.litellm.completion")
    def test_chat_raises_on_none_content(
        self, mock_completion, openai_settings
    ) -> None:
        mock_completion.return_value = _response(None)

        client = ChatClient(settings=openai_settings)
        with pytest.raises(LLMError, match="no content"):
            client.chat(system_prompt="s", user_prompt="u", model="gpt-4o")

    @pytest.mark.unit
    @patch("ekko.infrastructure.clients.chat.litellm.completion")
    def test_chat_passes_temperature_and_tokens(
        self, mock_completion, openai_settings
    ) -> None:
        mock_completion.return_value = _response("ok")

        client = ChatClient(settings=openai_settings)
        client.chat(
            system_prompt="s",
            user_prompt="u",
            model="gpt-4o",
            temperature=Temperature(0.7),
            max_completion_tokens=MaxTokens(2048),
        )

        call_kwargs = mock_completion.call_args[1]
        assert call_kwargs["temperature"] == 0.7
        assert call_kwargs["max_tokens"] == 2048

    @pytest.mark.unit
    @patch("ekko.infrastructure.clients.chat.litellm.completion")
    def test_chat_uses_azure_settings_for_azure_deployment(
        self,
        mock_completion,
        azure_settings,
    ) -> None:
        mock_completion.return_value = _response("ok")

        ChatClient(settings=azure_settings).chat(
            system_prompt="s",
            user_prompt="u",
            model="gpt-4o",
        )

        call_kwargs = mock_completion.call_args.kwargs
        assert call_kwargs["model"] == "azure/gpt-4o"
        assert call_kwargs["api_base"] == "https://test.openai.azure.com/"
        assert call_kwargs["api_version"] == "2025-02-01-preview"
        assert call_kwargs["api_key"] == "azure-key"
        assert "azure_ad_token_provider" not in call_kwargs

    @pytest.mark.unit
    @patch("ekko.infrastructure.clients.chat._azure_ad_token_provider")
    @patch("ekko.infrastructure.clients.chat.litellm.completion")
    def test_chat_without_azure_key_uses_entra_token_provider(
        self,
        mock_completion,
        mock_token_provider,
        azure_settings,
    ) -> None:
        mock_completion.return_value = _response("ok")
        keyless_settings = azure_settings.model_copy(update={"azure_openai_key": None})

        ChatClient(settings=keyless_settings).chat(
            system_prompt="s", user_prompt="u", model="gpt-4o"
        )

        call_kwargs = mock_completion.call_args.kwargs
        assert "api_key" not in call_kwargs
        assert (
            call_kwargs["azure_ad_token_provider"] is mock_token_provider.return_value
        )
        client = ChatClient.from_config(openai_settings)
        assert isinstance(client, ChatClient)


class TestChatClientAsync:
    """Test asynchronous chat method."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    @patch(
        "ekko.infrastructure.clients.chat.litellm.acompletion", new_callable=AsyncMock
    )
    async def test_achat_returns_response_text(
        self, mock_acompletion, openai_settings
    ) -> None:
        mock_acompletion.return_value = _response("Async hello")

        client = ChatClient(settings=openai_settings)
        result = await client.achat(
            system_prompt="You are helpful.",
            user_prompt="Say hello.",
            model="gpt-4o",
        )

        assert result == "Async hello"
        mock_acompletion.assert_called_once()
