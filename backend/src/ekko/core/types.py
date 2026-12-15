"""Core-layer shared type aliases and scalar wrappers.

Centralizes domain-agnostic type definitions used across layers.
Follows the project baseline for strict typing and scalar validation.
"""

from __future__ import annotations

from typing import Self, TypeIs

__all__ = [
    "BaseDict",
    "Confidence",
    "JSONDict",
    "JSONScalar",
    "JSONValue",
    "MaxTokens",
    "ModelDeploymentName",
    "Temperature",
]

_MAX_TOKENS_LIMIT = 1_000_000

_MIN_TEMPERATURE = 0.0
_MAX_TEMPERATURE = 2.0

_MIN_CONFIDENCE = 0.0
_MAX_CONFIDENCE = 1.0

# Transparent boundary name that decouples core ports from provider-specific
# deployment/model configuration types.
type ModelDeploymentName = str

type BaseDict = dict[str, object]
type JSONScalar = str | int | float | bool | None
type JSONValue = JSONScalar | list[JSONValue] | dict[str, JSONValue]
type JSONDict = dict[str, JSONValue]


def _is_int(value: object) -> TypeIs[int]:
    # bool subclasses int but is never a valid count.
    return isinstance(value, int) and not isinstance(value, bool)


def _is_real(value: object) -> TypeIs[int | float]:
    return _is_int(value) or isinstance(value, float)


class MaxTokens(int):
    """Maximum completion token count constrained to a positive integer range."""

    def __new__(cls, max_tokens: int) -> Self:
        """Validate a max tokens value, raising ``TypeError`` for non-integers and ``ValueError`` when out of bounds."""
        if not _is_int(max_tokens):
            msg = "'max_tokens' must be an integer"
            raise TypeError(msg)
        if max_tokens <= 0:
            msg = f"'max_tokens' must be positive, got: {max_tokens}"
            raise ValueError(msg)
        if max_tokens > _MAX_TOKENS_LIMIT:
            msg = f"'max_tokens' must not exceed {_MAX_TOKENS_LIMIT:,}, got: {max_tokens:,}"
            raise ValueError(msg)
        return super().__new__(cls, max_tokens)


class Temperature(float):
    """Sampling temperature constrained to the inclusive range ``[0.0, 2.0]``."""

    def __new__(cls, temperature: float) -> Self:
        """Validate a temperature; raise ``TypeError`` if non-numeric, ``ValueError`` if out of range."""
        if not _is_real(temperature):
            msg = "'temperature' must be a numeric value (int or float)"
            raise TypeError(msg)
        if not _MIN_TEMPERATURE <= temperature <= _MAX_TEMPERATURE:
            msg = f"'temperature' must be between {_MIN_TEMPERATURE} and {_MAX_TEMPERATURE}, got: {temperature}"
            raise ValueError(msg)
        return super().__new__(cls, temperature)


class Confidence(float):
    """Model confidence score constrained to the inclusive range ``[0.0, 1.0]``."""

    def __new__(cls, confidence: float) -> Self:
        """Validate a confidence; raise ``TypeError`` if non-numeric, ``ValueError`` if out of range."""
        if not _is_real(confidence):
            msg = "'confidence' must be a numeric value (int or float)"
            raise TypeError(msg)
        if not _MIN_CONFIDENCE <= confidence <= _MAX_CONFIDENCE:
            msg = f"'confidence' must be between {_MIN_CONFIDENCE} and {_MAX_CONFIDENCE}, got: {confidence}"
            raise ValueError(msg)
        return super().__new__(cls, confidence)
