"""Tests for AppConfig settings and nested facets."""

from __future__ import annotations

import importlib
import os
import sys
from typing import TYPE_CHECKING

from pydantic import ValidationError
import pytest

from ekko import PACKAGE_ROOT
from ekko.config.base import AppConfig, get_config
from ekko.config.enums import Environment, LogLevel, PIIPolicyProfile, PromptSource
import ekko.config.settings._shared as shared_module
from ekko.config.settings.server import ServerSettings

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path
    from types import ModuleType


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Clear cache and clean environment for deterministic test execution."""
    get_config.cache_clear()
    # Remove all EKKO_ vars to test defaults
    for key in list(os.environ.keys()):
        if key.startswith("EKKO_"):
            monkeypatch.delenv(key, raising=False)
    yield
    get_config.cache_clear()


class TestAppConfigDefaults:
    """Test default values when no environment variables are set."""

    @pytest.mark.unit
    def test_environment_defaults_to_local(self) -> None:
        """Environment defaults to LOCAL."""
        cfg = AppConfig(_env_file=None)
        assert cfg.environment == Environment.LOCAL

    @pytest.mark.unit
    def test_default_log_level(self) -> None:
        """Log level defaults to INFO."""
        cfg = AppConfig(_env_file=None)
        assert cfg.log_level == LogLevel.INFO

    @pytest.mark.unit
    def test_default_log_to_file(self) -> None:
        """Log to file defaults to True."""
        cfg = AppConfig(_env_file=None)
        assert cfg.log_to_file is True

    @pytest.mark.unit
    def test_default_pii_policy_profile(self) -> None:
        """PII policy profile defaults to ``standard``."""
        cfg = AppConfig(_env_file=None)
        assert cfg.pii_policy_profile is PIIPolicyProfile.STANDARD

    @pytest.mark.unit
    def test_unknown_pii_policy_profile_fails_fast(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An unknown PII profile is rejected instead of silently weakening policy."""
        monkeypatch.setenv("EKKO_PII_POLICY_PROFILE", "strcit")
        with pytest.raises(ValidationError, match="pii_policy_profile"):
            AppConfig(_env_file=None)


class TestExecutablePaths:
    """Test where the frozen executable keeps logs and finds configuration."""

    @pytest.fixture
    def frozen_shared(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> Iterator[ModuleType]:
        """Shared settings module re-imported as if running inside ``ekko.exe``."""
        monkeypatch.setattr(sys, "frozen", True, raising=False)
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
        yield importlib.reload(shared_module)
        monkeypatch.undo()
        importlib.reload(shared_module)

    @pytest.mark.unit
    def test_source_checkout_logs_under_backend(self) -> None:
        """A source checkout logs to ``backend/logs``."""
        assert PACKAGE_ROOT.parent.parent / "logs" == shared_module.DEFAULT_LOGS_DIR

    @pytest.mark.unit
    def test_executable_logs_under_local_app_data(
        self, frozen_shared: ModuleType, tmp_path: Path
    ) -> None:
        r"""The executable logs to ``%LOCALAPPDATA%\ekko\logs``, not its temp dir."""
        assert tmp_path / "ekko" / "logs" == frozen_shared.DEFAULT_LOGS_DIR

    @pytest.mark.unit
    def test_executable_reads_no_dotenv_files(self, frozen_shared: ModuleType) -> None:
        """The executable takes configuration from the process environment only."""
        assert frozen_shared.ConfiguredSettings.model_config["env_file"] == ()


class TestServerSettings:
    """Test server facet settings."""

    @pytest.mark.unit
    def test_default_server_settings(self) -> None:
        """Server defaults to local loopback on port 8000."""
        cfg = AppConfig(_env_file=None)
        assert cfg.server.host == "127.0.0.1"
        assert cfg.server.port == 8000
        assert cfg.server.open_browser is True

    @pytest.mark.unit
    def test_server_host_env_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """EKKO_SERVER__HOST sets server host."""
        monkeypatch.setenv("EKKO_SERVER__HOST", "0.0.0.0")  # noqa: S104 - parsed, never bound
        cfg = AppConfig(_env_file=None)
        assert cfg.server.host == "0.0.0.0"  # noqa: S104 - parsed, never bound

    @pytest.mark.unit
    def test_server_port_env_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """EKKO_SERVER__PORT sets server port."""
        monkeypatch.setenv("EKKO_SERVER__PORT", "9000")
        cfg = AppConfig(_env_file=None)
        assert cfg.server.port == 9000

    @pytest.mark.unit
    def test_server_open_browser_env_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """EKKO_SERVER__OPEN_BROWSER controls browser launch."""
        monkeypatch.setenv("EKKO_SERVER__OPEN_BROWSER", "false")
        cfg = AppConfig(_env_file=None)
        assert cfg.server.open_browser is False


class TestAudioSettings:
    """Test audio facet settings."""

    @pytest.mark.unit
    def test_default_audio_settings(self) -> None:
        """Audio defaults include enablement, IPC port, and hardware channels."""
        cfg = AppConfig(_env_file=None)
        assert cfg.audio.disabled is False
        assert cfg.audio.streamer_tcp_port == 6600
        assert cfg.audio.channels == 2

    @pytest.mark.unit
    def test_audio_disabled_env_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """EKKO_AUDIO__DISABLED disables audio."""
        monkeypatch.setenv("EKKO_AUDIO__DISABLED", "true")
        cfg = AppConfig(_env_file=None)
        assert cfg.audio.disabled is True

    @pytest.mark.unit
    def test_audio_streamer_tcp_port_env_var(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """EKKO_AUDIO__STREAMER_TCP_PORT sets TCP port."""
        monkeypatch.setenv("EKKO_AUDIO__STREAMER_TCP_PORT", "7000")
        cfg = AppConfig(_env_file=None)
        assert cfg.audio.streamer_tcp_port == 7000


class TestSpeechSettings:
    """Test speech facet settings."""

    @pytest.mark.unit
    def test_default_speech_settings(self) -> None:
        """Speech defaults to Danish, North Europe region."""
        cfg = AppConfig(_env_file=None)
        assert cfg.speech.key is None
        assert cfg.speech.region == "northeurope"
        assert cfg.speech.language == "da-DK"

    @pytest.mark.unit
    def test_speech_key_env_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """EKKO_SPEECH__KEY sets Azure Speech key."""
        monkeypatch.setenv("EKKO_SPEECH__KEY", "test-key")
        cfg = AppConfig(_env_file=None)
        assert cfg.speech.key.get_secret_value() == "test-key"

    @pytest.mark.unit
    def test_speech_region_env_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """EKKO_SPEECH__REGION sets Azure Speech region."""
        monkeypatch.setenv("EKKO_SPEECH__REGION", "westeurope")
        cfg = AppConfig(_env_file=None)
        assert cfg.speech.region == "westeurope"


class TestChatSettings:
    """Test chat facet settings."""

    @pytest.mark.unit
    def test_default_chat_settings(self) -> None:
        """Chat defaults to OpenAI with gpt-4.1-mini."""
        cfg = AppConfig(_env_file=None)
        assert cfg.chat.provider.value == "openai"
        assert cfg.chat.default_deployment == "gpt-4.1-mini"
        assert cfg.chat.fallback_deployments is None
        assert cfg.chat.openai_api_key is None

    @pytest.mark.unit
    def test_chat_provider_env_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """EKKO_CHAT__PROVIDER sets the chat provider."""
        monkeypatch.setenv("EKKO_CHAT__PROVIDER", "azure_openai")
        cfg = AppConfig(_env_file=None)
        assert cfg.chat.provider.value == "azure_openai"

    @pytest.mark.unit
    def test_chat_default_deployment_env_var(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """EKKO_CHAT__DEFAULT_DEPLOYMENT sets default model."""
        monkeypatch.setenv("EKKO_CHAT__DEFAULT_DEPLOYMENT", "gpt-4o")
        cfg = AppConfig(_env_file=None)
        assert cfg.chat.default_deployment == "gpt-4o"

    @pytest.mark.unit
    def test_chat_openai_api_key_env_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """EKKO_CHAT__OPENAI_API_KEY sets OpenAI key."""
        monkeypatch.setenv("EKKO_CHAT__OPENAI_API_KEY", "sk-test-key")
        cfg = AppConfig(_env_file=None)
        assert cfg.chat.openai_api_key.get_secret_value() == "sk-test-key"


class TestPromptSettings:
    """Test prompt and Langfuse facet settings."""

    @pytest.mark.unit
    def test_langfuse_source_without_credentials_fails_fast(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Selecting Langfuse without an API key pair is rejected at startup."""
        monkeypatch.setenv("EKKO_PROMPTS__SOURCE", "langfuse")
        with pytest.raises(ValidationError, match="EKKO_LANGFUSE__PUBLIC_KEY"):
            AppConfig(_env_file=None)

    @pytest.mark.unit
    def test_langfuse_source_with_credentials_and_pinned_version(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Langfuse credentials and a numeric version pin load from the environment."""
        monkeypatch.setenv("EKKO_PROMPTS__SOURCE", "langfuse")
        monkeypatch.setenv("EKKO_PROMPTS__VERSION", "3")
        monkeypatch.setenv("EKKO_LANGFUSE__PUBLIC_KEY", "pk-lf-test")
        monkeypatch.setenv("EKKO_LANGFUSE__SECRET_KEY", "sk-lf-test")
        cfg = AppConfig(_env_file=None)
        assert cfg.prompts.source is PromptSource.LANGFUSE
        assert cfg.prompts.version == 3
        assert cfg.langfuse.secret_key is not None
        assert cfg.langfuse.secret_key.get_secret_value() == "sk-lf-test"

    @pytest.mark.unit
    def test_non_numeric_prompt_version_is_rejected(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Langfuse versions are positive integers."""
        monkeypatch.setenv("EKKO_PROMPTS__VERSION", "v1.0")
        with pytest.raises(ValidationError):
            AppConfig(_env_file=None)


class TestFrozenConfiguration:
    """Test that configuration is frozen (immutable)."""

    @pytest.mark.unit
    def test_config_is_frozen(self) -> None:
        """AppConfig instances cannot be mutated."""
        cfg = AppConfig(_env_file=None)
        with pytest.raises(ValidationError):
            cfg.log_level = LogLevel.DEBUG

    @pytest.mark.unit
    def test_nested_facets_are_frozen(self) -> None:
        """Nested facets are also frozen."""
        cfg = AppConfig(_env_file=None)
        with pytest.raises(ValidationError):
            cfg.server.port = 9999


class TestExtraFieldsRejected:
    """Test that extra unknown fields are rejected."""

    @pytest.mark.unit
    @pytest.mark.parametrize(
        "values",
        [
            {"debug": True},
            {"server": {"reload": True}},
            {"graphql": {"allow_get_queries": True}},
            {"llm": {"track_costs": True}},
            {"audio": {"streamer_tcp_server_module_path": "arbitrary.module"}},
            {"audio": {"format": 8}},
            {"audio": {"frames_per_buffer": 1024}},
            {"audio": {"max_read_bytes": 100}},
            {"audio": {"wait_timeout_seconds": 2}},
        ],
    )
    def test_internal_policy_overrides_are_rejected(
        self, values: dict[str, object]
    ) -> None:
        """Verify internal policy overrides are rejected."""
        with pytest.raises(ValidationError, match="extra_forbidden"):
            AppConfig.model_validate(values)

    @pytest.mark.unit
    @pytest.mark.parametrize(
        "entry",
        [
            "EKKO_DEBUG=true",
            "EKKO_CHAT__TRACK_COSTS=true",
            "EKKO_AUDIO__FORMAT=8",
            "EKKO_SPEECH__RECOGNITION_MODE=interactive",
        ],
    )
    def test_removed_dotenv_settings_fail_startup(
        self, tmp_path: Path, entry: str
    ) -> None:
        """Verify removed dotenv settings fail startup."""
        env_file = tmp_path / ".env"
        env_file.write_text(entry, encoding="utf-8")

        with pytest.raises(ValidationError, match="extra_forbidden"):
            AppConfig(_env_file=env_file)

    @pytest.mark.unit
    def test_model_construction_with_explicit_extra_field_raises(self) -> None:
        """Construction with extra field raises ValidationError."""
        with pytest.raises(ValidationError, match="extra_forbidden"):
            AppConfig.model_validate({"unknown_field": "value"})

    @pytest.mark.unit
    def test_nested_extra_field_raises(self) -> None:
        """Construction with extra nested field raises ValidationError."""
        with pytest.raises(ValidationError, match="extra_forbidden"):
            AppConfig.model_validate(
                {"server": {"host": "127.0.0.1", "unknown_field": "value"}}
            )


class TestGetConfigCaching:
    """Test that get_config() uses LRU caching."""

    @pytest.mark.unit
    def test_get_config_returns_same_instance(self) -> None:
        """get_config() returns the same instance on repeated calls."""
        cfg1 = get_config()
        cfg2 = get_config()
        assert cfg1 is cfg2

    @pytest.mark.unit
    def test_cache_clear_reloads_config(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """get_config.cache_clear() forces reload on next call."""
        get_config.cache_clear()
        cfg1 = get_config()
        monkeypatch.setenv("EKKO_LOG_LEVEL", "DEBUG")
        get_config.cache_clear()
        cfg2 = get_config()
        assert cfg1.log_level is LogLevel.INFO
        assert cfg2.log_level is LogLevel.DEBUG


class TestPortValidation:
    """Test port number bounds validation."""

    @pytest.mark.unit
    def test_port_min_bound(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Port must be >= 1."""
        monkeypatch.setenv("EKKO_SERVER__PORT", "0")
        with pytest.raises(ValidationError):
            AppConfig(_env_file=None)

    @pytest.mark.unit
    def test_port_max_bound(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Port must be <= 65535."""
        monkeypatch.setenv("EKKO_SERVER__PORT", "65536")
        with pytest.raises(ValidationError):
            AppConfig(_env_file=None)


class TestLogLevel:
    """Test LogLevel StrEnum parsing."""

    @pytest.mark.unit
    def test_log_level_env_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """EKKO_LOG_LEVEL sets root logger level."""
        monkeypatch.setenv("EKKO_LOG_LEVEL", "DEBUG")
        cfg = AppConfig(_env_file=None)
        assert cfg.log_level == LogLevel.DEBUG

    @pytest.mark.unit
    def test_log_level_case_sensitive(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Log levels are case-sensitive."""
        monkeypatch.setenv("EKKO_LOG_LEVEL", "debug")
        with pytest.raises(ValidationError):
            AppConfig(_env_file=None)


class TestEnvironment:
    """Test Environment StrEnum parsing."""

    @pytest.mark.unit
    def test_environment_env_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """EKKO_ENVIRONMENT sets deployment context."""
        monkeypatch.setenv("EKKO_ENVIRONMENT", "prod")
        cfg = AppConfig(_env_file=None)
        assert cfg.environment == Environment.PROD

    @pytest.mark.unit
    def test_all_environments_valid(self) -> None:
        """All Environment members are valid config values."""
        for env in Environment:
            cfg = AppConfig(environment=env, _env_file=None)
            assert cfg.environment == env


class TestModelCopyForFrozenUpdate:
    """Test model_copy() for updating frozen models."""

    @pytest.mark.unit
    def test_update_nested_facet(self) -> None:
        """model_copy(update=...) creates new instance with changes."""
        cfg = AppConfig(_env_file=None)
        assert cfg.server.port == 8000
        cfg2 = cfg.model_copy(update={"server": ServerSettings(port=9000)})
        assert cfg.server.port == 8000  # Original unchanged
        assert cfg2.server.port == 9000  # New instance has change
