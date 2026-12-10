"""Audio-related enums."""

from __future__ import annotations

from enum import IntEnum, StrEnum, unique


@unique
class AudioChannel(IntEnum):
    """Audio channel count."""

    MONO = 1
    STEREO = 2


@unique
class SampleRate(IntEnum):
    """Supported audio sample rates in hertz."""

    SR_8000 = 8000
    SR_16000 = 16000
    SR_22050 = 22050
    SR_44100 = 44100
    SR_48000 = 48000
    SR_96000 = 96000


@unique
class AudioQueueName(StrEnum):
    """Named audio stream queues for the STT pipeline."""

    SYSTEM = "sys-queue"
    MICROPHONE = "mic-queue"


__all__ = ["AudioChannel", "AudioQueueName", "SampleRate"]
