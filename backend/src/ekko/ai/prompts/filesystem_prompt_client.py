"""Filesystem prompt client serving the templates bundled with the package."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Final, final

from ekko.core.enums import Prompt  # noqa: TC001  # used at runtime as a cache key
from ekko.core.exceptions import PromptError
from ekko.core.value_objects import ResolvedPrompt

TEMPLATES_DIR: Final[Path] = Path(__file__).parent / "templates"
TEMPLATE_SUFFIX: Final[str] = ".prompt.md"
SELECTOR: Final[str] = "filesystem"
_LOCAL_VERSION_DIGEST_LENGTH = 8


@final
class FilesystemPromptClient:
    """Bundled-template implementation of ``PromptPort``."""

    def __init__(self, *, templates_dir: Path = TEMPLATES_DIR):
        """Initialize the client.

        Args:
            templates_dir (Path): Directory holding ``<prompt>.prompt.md`` templates.
        """
        self._templates_dir = templates_dir
        self._cache: dict[Prompt, ResolvedPrompt] = {}

    @property
    def selector(self) -> str:
        """Human-readable description of the active prompt source."""
        return SELECTOR

    def resolve(self, prompt: Prompt) -> ResolvedPrompt:
        """Read a bundled template versioned by content digest; raise ``PromptError`` if unreadable."""
        if cached := self._cache.get(prompt):
            return cached
        path = self._templates_dir / f"{prompt.value}{TEMPLATE_SUFFIX}"
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            msg = f"Prompt template '{prompt.value}' is unavailable."
            raise PromptError(msg) from exc
        digest = hashlib.sha256(text.encode()).hexdigest()[
            :_LOCAL_VERSION_DIGEST_LENGTH
        ]
        resolved = ResolvedPrompt(prompt=prompt, version=f"local-{digest}", text=text)
        self._cache[prompt] = resolved
        return resolved
