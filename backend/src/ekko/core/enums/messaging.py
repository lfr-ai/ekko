"""Speech recognition enums."""

from __future__ import annotations

from enum import StrEnum, auto, unique


@unique
class RecognitionMode(StrEnum):
    """Recognition mode identifying the speaker source."""

    ADVISOR = auto()
    CUSTOMER = auto()


__all__ = ["RecognitionMode"]
