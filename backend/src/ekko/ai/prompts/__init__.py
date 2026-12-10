"""Prompt template adapters implementing ``PromptPort``.

``FilesystemPromptClient`` serves the bundled ``templates/``; ``LangfusePromptClient``
(in ``langfuse_prompt_client``, imported lazily) serves managed, versioned prompts from Langfuse.
"""

from ekko.ai.prompts.filesystem_prompt_client import (
    TEMPLATES_DIR,
    FilesystemPromptClient,
)

__all__ = [
    "TEMPLATES_DIR",
    "FilesystemPromptClient",
]
