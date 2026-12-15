"""Tests for evaluator backtest naming and metadata."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from ekko.cli.evaluator import (
    PromptVersion,
    build_backtest_metadata,
    build_backtest_run_name,
    main,
)
from ekko.core.enums import Prompt
from ekko.core.exceptions import PromptError
from ekko.core.value_objects import ResolvedPrompt


@pytest.mark.unit
def test_build_backtest_run_name_with_prompt_versions_includes_version_tokens() -> None:
    """Include prompt version tokens in backtest run name."""
    prompt_versions = {
        Prompt.SUMMARY_CHUNKS: ResolvedPrompt(
            prompt=Prompt.SUMMARY_CHUNKS, version="2", text="Summarize {{content}}"
        ),
        Prompt.SUMMARIZER_SYSTEM: ResolvedPrompt(
            prompt=Prompt.SUMMARIZER_SYSTEM, version="1", text="Be concise."
        ),
    }

    run_name = build_backtest_run_name(
        dataset_label="customer-support-regression",
        model_label="gpt-4o-2024-08-06",
        prompt_versions=prompt_versions,
        now_utc=datetime(2026, 2, 3, 4, 5, 6, tzinfo=UTC),
    )

    assert "sum2" in run_name
    assert "sys1" in run_name
    assert run_name.endswith("20260203-040506")


@pytest.mark.unit
def test_build_backtest_metadata_records_resolved_version_and_checksum(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Record resolved prompt version and checksum in metadata."""
    resolved = ResolvedPrompt(
        prompt=Prompt.SUMMARY_CHUNKS, version="3", text="Summarize {{content}}"
    )
    monkeypatch.setattr(
        "ekko.cli.evaluator.resolve_active_prompts",
        lambda: {Prompt.SUMMARY_CHUNKS: resolved},
    )

    metadata = build_backtest_metadata(
        dataset_label="eval-dataset",
        model_label="gpt-4o-mini",
        now_utc=datetime(2026, 2, 3, 4, 5, 6, tzinfo=UTC),
    )

    assert metadata.prompt_versions == {
        Prompt.SUMMARY_CHUNKS: PromptVersion(version="3", checksum=resolved.checksum)
    }


@pytest.mark.unit
def test_build_backtest_run_name_with_no_prompt_versions_uses_placeholder_segment() -> (
    None
):
    """Use placeholder segment when no prompt versions provided."""
    run_name = build_backtest_run_name(
        dataset_label="dataset",
        model_label="gpt-4o",
        prompt_versions={},
        now_utc=datetime(2026, 2, 3, 4, 5, 6, tzinfo=UTC),
    )

    assert "-noprompts-" in run_name


@pytest.mark.unit
def test_main_with_unresolvable_prompt_exits_with_error_message(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Exit with status 1 and a one-line error when a prompt cannot be resolved."""

    def _raise_prompt_error() -> None:
        msg = "prompt unavailable"
        raise PromptError(msg)

    monkeypatch.setattr(
        "ekko.cli.evaluator.resolve_active_prompts", _raise_prompt_error
    )

    with pytest.raises(SystemExit) as exit_info:
        main(["run-name", "--dataset-label", "d", "--model-label", "m"])

    assert exit_info.value.code == 1
    assert "error: prompt unavailable" in capsys.readouterr().err
