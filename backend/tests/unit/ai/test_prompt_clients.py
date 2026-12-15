"""Tests for the filesystem and Langfuse prompt clients."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING
from unittest.mock import MagicMock

from langfuse import Langfuse
from langfuse.api import NotFoundError
from langfuse.api.core import ApiError
from langfuse.model import TextPromptClient
import pytest

from ekko.ai.prompts import FilesystemPromptClient
from ekko.ai.prompts.langfuse_prompt_client import LangfusePromptClient
from ekko.core.enums import Prompt
from ekko.core.exceptions import PromptError

if TYPE_CHECKING:
    from pathlib import Path

_SERVER_ERROR_STATUS = 503
_SINGLE_BRACE_PLACEHOLDER = re.compile(r"(?<!\{)\{\w+\}(?!\})")


def _text_prompt(*, version: int, text: str) -> MagicMock:
    managed = MagicMock(spec=TextPromptClient)
    managed.version = version
    managed.prompt = text
    return managed


def _langfuse_client(
    sdk: MagicMock, *, version: int | None = None
) -> LangfusePromptClient:
    return LangfusePromptClient(
        langfuse=sdk,
        label="production",
        version=version,
        cache_ttl_seconds=60,
        fetch_timeout_seconds=5,
    )


@pytest.mark.unit
@pytest.mark.parametrize("prompt", list(Prompt))
def test_filesystem_client_resolves_every_bundled_template(prompt: Prompt) -> None:
    """Resolve all bundled prompt templates."""
    resolved = FilesystemPromptClient().resolve(prompt)

    assert resolved.text.strip()
    assert resolved.version == f"local-{resolved.checksum[:8]}"


@pytest.mark.unit
def test_filesystem_client_missing_template_raises_prompt_error(tmp_path: Path) -> None:
    """Raise PromptError when template is missing."""
    with pytest.raises(PromptError, match="summary_chunks"):
        FilesystemPromptClient(templates_dir=tmp_path).resolve(Prompt.SUMMARY_CHUNKS)


@pytest.mark.unit
def test_langfuse_client_resolves_by_label_when_no_version_is_pinned() -> None:
    """Resolve by label when version is not pinned."""
    sdk = MagicMock(spec=Langfuse)
    sdk.get_prompt.return_value = _text_prompt(version=7, text="Summarize {{content}}")

    resolved = _langfuse_client(sdk).resolve(Prompt.SUMMARY_CHUNKS)

    assert (resolved.version, resolved.text) == ("7", "Summarize {{content}}")
    kwargs = sdk.get_prompt.call_args.kwargs
    assert (kwargs["label"], kwargs["version"]) == ("production", None)


@pytest.mark.unit
def test_langfuse_client_pinned_version_overrides_label() -> None:
    """Pinned version overrides label selection."""
    sdk = MagicMock(spec=Langfuse)
    sdk.get_prompt.return_value = _text_prompt(version=3, text="Be helpful.")

    client = _langfuse_client(sdk, version=3)
    client.resolve(Prompt.SUMMARIZER_SYSTEM)

    kwargs = sdk.get_prompt.call_args.kwargs
    assert (kwargs["label"], kwargs["version"]) == (None, 3)
    assert client.selector == "langfuse@v3"


@pytest.mark.unit
def test_langfuse_client_fetch_failure_fails_closed() -> None:
    """Fail closed when fetch fails."""
    sdk = MagicMock(spec=Langfuse)
    sdk.get_prompt.side_effect = ApiError(
        status_code=_SERVER_ERROR_STATUS, body="unavailable"
    )

    with pytest.raises(PromptError, match="langfuse@production"):
        _langfuse_client(sdk).resolve(Prompt.SUMMARY_CHUNKS)


@pytest.mark.unit
def test_langfuse_publish_unchanged_template_only_moves_labels() -> None:
    """Move labels without publishing new version for unchanged template."""
    sdk = MagicMock(spec=Langfuse)
    sdk.get_prompt.return_value = _text_prompt(version=4, text="same")

    version = _langfuse_client(sdk).publish(
        prompt=Prompt.SUMMARY_CHUNKS, text="same", labels=["production"]
    )

    assert version == 4
    sdk.create_prompt.assert_not_called()
    sdk.update_prompt.assert_called_once_with(
        name="summary_chunks", version=4, new_labels=["production"]
    )


@pytest.mark.unit
def test_langfuse_publish_new_prompt_creates_first_version() -> None:
    """Create first version when publishing new prompt."""
    sdk = MagicMock(spec=Langfuse)
    sdk.get_prompt.side_effect = NotFoundError(body="missing")
    sdk.create_prompt.return_value = _text_prompt(version=1, text="new")

    version = _langfuse_client(sdk).publish(
        prompt=Prompt.SUMMARY_CHUNKS,
        text="new",
        labels=[],
        commit_message="Initial import",
    )

    assert version == 1
    sdk.create_prompt.assert_called_once_with(
        name="summary_chunks",
        prompt="new",
        type="text",
        labels=[],
        commit_message="Initial import",
    )


@pytest.mark.unit
@pytest.mark.parametrize("prompt", list(Prompt))
def test_bundled_templates_use_only_langfuse_variables(prompt: Prompt) -> None:
    """Bundled templates use only Langfuse-style variables."""
    text = FilesystemPromptClient().resolve(prompt).text

    assert not _SINGLE_BRACE_PLACEHOLDER.search(text), (
        "use {{variable}}, not {variable}"
    )
