"""Dependency-injection container.

Each service is built once on first access and reused for the lifetime of the
container.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from typing import TYPE_CHECKING, final

from ekko.ai.pii.anonymizer import PIIAnonymizer
from ekko.ai.prompts import FilesystemPromptClient
from ekko.ai.prompts.langfuse_prompt_client import LangfusePromptClient
from ekko.application.services.pii_service import PIIService
from ekko.application.services.prompt_catalog_service import PromptCatalogService
from ekko.application.services.recording_session_manager import RecordingSessionManager
from ekko.application.services.summarizer_service import SummarizerService
from ekko.application.services.transcript_broadcaster import TranscriptBroadcaster
from ekko.config.enums import PIIPolicyProfile, PromptSource
from ekko.infrastructure.audio_streamer.audio_streamer_controller import (
    AudioStreamerController,
)
from ekko.infrastructure.clients.chat_client import ChatClient
from ekko.infrastructure.clients.chat_router import ChatRouter
from ekko.infrastructure.factories.stt_factory import create_azure_speech_stt
from ekko.infrastructure.telemetry.opentelemetry_metrics_adapter import (
    OpenTelemetryMetricsAdapter,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from ekko.config.base import AppConfig
    from ekko.core.ports import (
        AudioStreamerControllerPort,
        ChatPort,
        PIIAnonymizerPort,
        PromptPort,
        STTPort,
    )
    from ekko.core.ports.external.metrics_port import MetricsPort
    from ekko.core.value_objects import TranscriptSegment


# Note: slots=True omitted — cached_property requires __dict__
@final
@dataclass(frozen=True, kw_only=True)
class Container:
    """Application-scoped DI container.

    Usage::

        container = Container(settings=get_config())
        chat = container.chat_client
    """

    settings: AppConfig

    # ── Chat / LLM ────────────────────────────────────────────
    @cached_property
    def chat_router(self) -> ChatRouter | None:
        """Lazily build the chat Router if fallback deployments are configured."""
        if not self.settings.chat.fallback_deployments:
            return None

        return ChatRouter.from_config(self.settings.chat)

    @cached_property
    def metrics_port(self) -> MetricsPort:
        """Lazily build the OpenTelemetry metrics adapter."""
        return OpenTelemetryMetricsAdapter()

    @cached_property
    def chat_client(self) -> ChatPort:
        """Lazily build the chat client with Router and MetricsPort wired."""
        return ChatClient.from_config(
            self.settings.chat,
            router=self.chat_router,
            metrics_port=self.metrics_port,
        )

    # ── STT ──────────────────────────────────────────────────
    def build_stt_service(
        self,
        *,
        on_transcript: Callable[[TranscriptSegment], object] | None = None,
    ) -> STTPort:
        """Build an STT service with request-specific callbacks."""
        return create_azure_speech_stt(
            settings=self.settings.speech, on_transcript=on_transcript
        )

    # ── Audio ────────────────────────────────────────────────
    @cached_property
    def audio_controller(self) -> AudioStreamerControllerPort:
        """Lazily build the audio streamer controller."""
        return AudioStreamerController(self.settings)

    # ── PII ──────────────────────────────────────────────────
    @cached_property
    def pii_anonymizer(self) -> PIIAnonymizerPort:
        """Lazily build the PII anonymizer."""
        return PIIAnonymizer()

    @cached_property
    def pii_service(self) -> PIIService:
        """Lazily build the PII policy service."""
        return PIIService(
            anonymizer=self.pii_anonymizer,
            strict=self.settings.pii_policy_profile is PIIPolicyProfile.STRICT,
        )

    # ── Prompts ────────────────────────────────────────────────
    @cached_property
    def prompt_client(self) -> PromptPort:
        """Lazily build the prompt client for the configured source."""
        if self.settings.prompts.source is PromptSource.LANGFUSE:
            return LangfusePromptClient.from_config(self.settings)

        return FilesystemPromptClient()

    @cached_property
    def prompt_catalog_service(self) -> PromptCatalogService:
        """Lazily build the prompt catalog service."""
        return PromptCatalogService(prompt_client=self.prompt_client)

    @cached_property
    def transcript_broadcaster(self) -> TranscriptBroadcaster:
        """Lazily build the live transcript broadcaster."""
        return TranscriptBroadcaster()

    @cached_property
    def session_manager(self) -> RecordingSessionManager:
        """Lazily build the recording session manager."""
        return RecordingSessionManager()

    # ── Application services ─────────────────────────────────
    @cached_property
    def summarizer_service(self) -> SummarizerService:
        """Lazily build the summarizer service."""
        return SummarizerService(
            gateway=self.chat_client,
            prompt_client=self.prompt_client,
            pii_service=self.pii_service,
            model=self.settings.chat.default_deployment,
        )
