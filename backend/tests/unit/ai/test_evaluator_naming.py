"""Tests for evaluator backtest naming and metadata."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from ekko.cli.evaluator import build_backtest_metadata, build_backtest_run_name
from ekko.core.enums import Prompt
from ekko.core.value_objects import ResolvedPrompt


@pytest.mark.unit
def test_build_backtest_run_name_with_prompt_versions_includes_version_tokens() -> None:
    """Include prompt version tokens in backtest run name."""
    prompt_versions = {
        "summary_chunks": ResolvedPrompt(
            prompt=Prompt.SUMMARY_CHUNKS, version="2", text="Summarize {{content}}"
        ),
        "summarizer_system": ResolvedPrompt(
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
        lambda: {"summary_chunks": resolved},
    )

    metadata = build_backtest_metadata(
        dataset_label="eval-dataset",
        model_label="gpt-4o-mini",
        now_utc=datetime(2026, 2, 3, 4, 5, 6, tzinfo=UTC),
    )

    assert metadata["prompt_versions"] == {
        "summary_chunks": {"version": "3", "checksum": resolved.checksum}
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
