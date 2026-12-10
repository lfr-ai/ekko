"""Unit tests for chat configuration and settings."""

from __future__ import annotations

from pydantic import SecretStr
import pytest

from ekko.config.enums import ChatModel, ChatProvider
from ekko.config.settings.chat import ChatSettings


class TestChatSettings:
    """Test typed chat settings and configuration."""

    @pytest.mark.unit
    def test_defaults_without_configuration(self) -> None:
        """Test default values when no configuration is provided."""
        settings = ChatSettings()
        assert settings.provider == ChatProvider.OPENAI
        assert settings.default_deployment == ChatModel.GPT_4O_MINI
        assert settings.fallback_deployments is None
        assert settings.litellm_api_key is None
        assert settings.litellm_api_base is None
        assert settings.litellm_api_version is None

    @pytest.mark.unit
    def test_default_model_setting(self) -> None:
        """Test configuration of default deployment model."""
        settings = ChatSettings(default_deployment="gpt-4o")
        assert settings.default_deployment == "gpt-4o"

    @pytest.mark.unit
    def test_fallback_deployments_setting(self) -> None:
        """Test configuration of optional fallback deployment list."""
        fallbacks = ["gpt-4o", "gpt-4-turbo", "gpt-4"]
        settings = ChatSettings(fallback_deployments=fallbacks)
        assert settings.fallback_deployments == fallbacks

    @pytest.mark.unit
    def test_generic_litellm_settings(self) -> None:
        """Test generic LiteLLM API configuration fields."""
        settings = ChatSettings(
            litellm_api_key=SecretStr("sk-test-key"),
            litellm_api_base="https://api.example.com/v1",
            litellm_api_version="2024-10-01",
        )
        assert settings.litellm_api_key.get_secret_value() == "sk-test-key"
        assert settings.litellm_api_base == "https://api.example.com/v1"
        assert settings.litellm_api_version == "2024-10-01"

    @pytest.mark.unit
    def test_azure_openai_with_fallback(self) -> None:
        """Test Azure OpenAI provider with fallback deployments."""
        fallbacks = ["deployment-prod", "deployment-secondary"]
        settings = ChatSettings(
            provider=ChatProvider.AZURE_OPENAI,
            default_deployment="deployment-primary",
            fallback_deployments=fallbacks,
            azure_openai_endpoint="https://test.openai.azure.com/",
            azure_openai_key=SecretStr("test-key"),
        )
        assert settings.provider == ChatProvider.AZURE_OPENAI
        assert settings.default_deployment == "deployment-primary"
        assert settings.fallback_deployments == fallbacks

    @pytest.mark.unit
    def test_empty_fallback_list_preserves_direct_call(self) -> None:
        """Test that empty fallback list preserves direct single-model behavior."""
        settings = ChatSettings(
            default_deployment="gpt-4o",
            fallback_deployments=None,  # Empty/not configured
        )
        # Fallback deployments should remain None (no Router constructed)
        assert settings.fallback_deployments is None

    @pytest.mark.unit
    def test_multiple_deployment_types(self) -> None:
        """Test configuration with mixed provider-qualified names."""
        fallbacks = [
            "gpt-4o",  # Default provider suffix applies
            "anthropic/claude-3-opus",  # Already prefixed
            "azure/deployment-prod",  # Already prefixed
        ]
        settings = ChatSettings(
            fallback_deployments=fallbacks,
        )
        assert settings.fallback_deployments == fallbacks
