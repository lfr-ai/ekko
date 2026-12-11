"""Authoritative domain enums for the Ekko project.

Re-exports every enum from the sub-modules (``from ekko.core.enums import X``).

Configuration-level enums (Environment, ChatProvider, PromptSource, LogLevel,
LogFormat, PIIPolicyProfile) live in ``ekko.config.enums`` and are imported from there.
"""

from ekko.core.enums.ai import LLMOperation, Prompt
from ekko.core.enums.audio import (
    AudioChannel,
    AudioQueueName,
    SampleRate,
    StreamCommand,
    StreamReply,
)
from ekko.core.enums.messaging import RecognitionMode
from ekko.core.enums.pii import PIIEntityType, PIIPolicyErrorCode

__all__ = [
    "AudioChannel",
    "AudioQueueName",
    "LLMOperation",
    "PIIEntityType",
    "PIIPolicyErrorCode",
    "Prompt",
    "RecognitionMode",
    "SampleRate",
    "StreamCommand",
    "StreamReply",
]
