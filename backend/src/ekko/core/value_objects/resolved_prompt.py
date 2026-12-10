"""Resolved prompt value object: template text pinned to the version it came from."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ekko.core.enums import Prompt

# Langfuse prompt variables: ``{{name}}`` with optional inner whitespace.
_VARIABLE_PATTERN = re.compile(r"\{\{(.*?)\}\}", re.DOTALL)


@dataclass(frozen=True, kw_only=True, slots=True)
class ResolvedPrompt:
    """Prompt template text with the version it resolved to."""

    prompt: Prompt
    version: str
    text: str

    @property
    def checksum(self) -> str:
        """SHA-256 hex digest of the template text."""
        return hashlib.sha256(self.text.encode()).hexdigest()

    def compile(self, **variables: str) -> str:
        """Render the template by substituting ``{{variable}}`` placeholders like Langfuse ``prompt.compile``.

        Unknown placeholders are left untouched, so a template edited in Langfuse
        never fails at render time.
        """

        def _substitute(match: re.Match[str]) -> str:
            return variables.get(match.group(1).strip(), match.group(0))

        return _VARIABLE_PATTERN.sub(_substitute, self.text)
