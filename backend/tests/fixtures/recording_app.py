"""Production HTTP/SSE flow with deterministic audio and chat boundaries."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

from ekko.application.services.summarizer_service import SummarizerService
from ekko.composition.app_factory import create_app as create_production_app
from ekko.core.enums import StreamCommand, StreamReply
from ekko.core.value_objects import SOURCE_MICROPHONE, TranscriptSegment

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Awaitable, Callable

    from fastapi import FastAPI

    from ekko.core.types import MaxTokens, ModelDeploymentName, Temperature
_EARLY_TEXT = "The team agreed to publish the release."
_LATE_TEXT = "Morgan will prepare the release notes."


class FixtureController:
    """Acknowledge real capture command values without accessing devices."""

    async def device_check(self) -> None:
        """Devices are deterministic in this fixture."""

    async def send_command(self, command: str) -> str:
        """Acknowledge only commands the recording API actually uses."""
        if command == StreamCommand.START_STREAM:
            return StreamReply.STARTED
        if command == StreamCommand.PAUSE_STREAM:
            return StreamReply.PAUSED
        msg = f"Unexpected fixture command: {command}"
        raise ValueError(msg)


class FixtureSpeech:
    """Emit one live segment and one final utterance during SDK shutdown."""

    def __init__(self, on_transcript: Callable[[TranscriptSegment], Awaitable[None]]):
        """Keep the production async transcript boundary.

        Args:
            on_transcript (Callable[[TranscriptSegment], Awaitable[None]]):
                Production callback for accepted recognition results.
        """
        self.on_transcript = on_transcript

    async def start(self) -> None:
        """Exercise SSE replay when speech precedes the browser subscription."""
        await self.on_transcript(
            TranscriptSegment(text=_EARLY_TEXT, source=SOURCE_MICROPHONE)
        )

    async def ensure_queue(self, name: str) -> None:
        """Accept both production audio queue names."""

    async def stop(self) -> None:
        """Finalize the authoritative transcript before stop responds."""
        await self.on_transcript(
            TranscriptSegment(text=_LATE_TEXT, source=SOURCE_MICROPHONE)
        )


class FixtureChat:
    """Reject incomplete provider input instead of masking dropped utterances."""

    def chat(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: ModelDeploymentName,
        max_completion_tokens: MaxTokens,
        temperature: Temperature,
    ) -> str:
        """Produce a deterministic summary only from the complete transcript."""
        _ = (system_prompt, model, max_completion_tokens, temperature)
        if _EARLY_TEXT not in user_prompt or "release notes" not in user_prompt:
            msg = "Final speech was missing from the provider input"
            raise ValueError(msg)
        return (
            "## Decisions\nPublish the release.\n## Next steps\nPrepare release notes."
        )


def create_app() -> FastAPI:
    """Compose the real app and replace only hardware/provider boundaries."""
    app = create_production_app()
    production_lifespan = app.router.lifespan_context

    @asynccontextmanager
    async def recording_lifespan(application: FastAPI) -> AsyncIterator[None]:
        async with production_lifespan(application):
            container = application.state.container

            async def on_transcript(segment: TranscriptSegment) -> None:
                await application.state.session_manager.add_segment(segment)
                application.state.transcript_broadcaster.publish(segment)

            async def drain_audio() -> None:
                """The fixture has no outstanding PCM receivers."""

            application.state.controller = FixtureController()
            application.state.stt = FixtureSpeech(on_transcript)
            application.state.drain_audio = drain_audio
            application.state.audio_ready = True
            application.state.summarizer_service = SummarizerService(
                gateway=FixtureChat(),
                prompt_client=container.prompt_client,
                pii_service=container.pii_service,
                model=container.settings.chat.default_deployment,
            )
            yield

    app.router.lifespan_context = recording_lifespan
    return app
