"""Prompt port for resolving versioned prompt templates."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from ekko.core.enums import Prompt
    from ekko.core.value_objects import ResolvedPrompt


@runtime_checkable
class PromptPort(Protocol):
    """Port for resolving versioned prompt templates by key."""

    @property
    def selector(self) -> str:
        """Human-readable description of the active prompt source and selector."""
        ...

    def resolve(self, prompt: Prompt) -> ResolvedPrompt:
        """Resolve a prompt's active template and version; raise ``PromptError`` on failure."""
        ...
