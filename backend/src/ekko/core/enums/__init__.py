"""Authoritative domain enums for the Ekko project.

Re-exports every enum from the sub-modules (``from ekko.core.enums import X``).

Configuration-level enums (Environment, ChatModel, ChatProvider, LogLevel,
PromptSource) live in ``ekko.config.enums`` and are imported from there.
"""

from ekko.core.enums.ai import Prompt
from ekko.core.enums.audio import (
    AudioChannel,
    AudioQueueName,
    SampleRate,
    StreamCommand,
    StreamReply,
)
from ekko.core.enums.messaging import RecognitionMode

__all__ = [
    "AudioChannel",
    "AudioQueueName",
    "Prompt",
    "RecognitionMode",
    "SampleRate",
    "StreamCommand",
    "StreamReply",
]
