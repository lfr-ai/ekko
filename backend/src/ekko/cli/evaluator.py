"""Evaluator utilities for reproducible backtest naming and metadata."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
import re
import sys
from typing import TYPE_CHECKING, Final

from ekko.composition.container import Container
from ekko.config.base import get_config
from ekko.core.enums import Prompt

if TYPE_CHECKING:
    from ekko.core.value_objects import ResolvedPrompt

DEFAULT_BACKTEST_PREFIX: Final[str] = "backtest"
_MAX_SEGMENT_LENGTH = 48
_JSON_INDENT = 2
_MAX_RUN_NAME_LENGTH = 180
_INVALID_SLUG_PATTERN = re.compile(r"[^a-z0-9]+")

PROMPT_KEY_ALIASES: Final[dict[str, str]] = {
    "summary_chunks": "sum",
    "conversational_system": "conv",
}
NO_PROMPTS_SEGMENT: Final[str] = "noprompts"


def resolve_active_prompts() -> dict[str, ResolvedPrompt]:
    """Resolve every prompt through the configured prompt source, keyed by prompt name."""
    client = Container(settings=get_config()).prompt_client
    return {prompt.value: client.resolve(prompt) for prompt in Prompt}


def _slugify(*, value: str, fallback: str) -> str:
    lowered = value.strip().lower()
    normalized = _INVALID_SLUG_PATTERN.sub("-", lowered).strip("-")
    if not normalized:
        normalized = fallback
    return normalized[:_MAX_SEGMENT_LENGTH]


def _build_prompt_version_segment(*, prompt_versions: dict[str, ResolvedPrompt]) -> str:
    if not prompt_versions:
        return NO_PROMPTS_SEGMENT

    segments = []
    for prompt_key, info in sorted(prompt_versions.items()):
        alias = PROMPT_KEY_ALIASES.get(prompt_key, prompt_key)
        alias_slug = _slugify(value=alias, fallback="prompt")
        version_slug = _slugify(value=info.version, fallback="source")
        segments.append(f"{alias_slug}{version_slug}")

    return ".".join(segments)


def build_backtest_run_name(
    *,
    dataset_label: str,
    model_label: str,
    prefix: str = DEFAULT_BACKTEST_PREFIX,
    prompt_versions: dict[str, ResolvedPrompt] | None = None,
    now_utc: datetime | None = None,
) -> str:
    """Build a deterministic, prompt-version-aware backtest run name."""
    active_prompt_versions = (
        resolve_active_prompts() if prompt_versions is None else prompt_versions
    )
    timestamp = (now_utc or datetime.now(tz=UTC)).strftime("%Y%m%d-%H%M%S")

    segments = [
        _slugify(value=prefix, fallback=DEFAULT_BACKTEST_PREFIX),
        _slugify(value=dataset_label, fallback="dataset"),
        _slugify(value=model_label, fallback="model"),
        _build_prompt_version_segment(prompt_versions=active_prompt_versions),
        timestamp,
    ]
    run_name = "-".join(segments)
    return run_name[:_MAX_RUN_NAME_LENGTH]


def build_backtest_metadata(
    *,
    dataset_label: str,
    model_label: str,
    prefix: str = DEFAULT_BACKTEST_PREFIX,
    now_utc: datetime | None = None,
) -> dict[str, object]:
    """Build structured backtest metadata with prompt version traceability."""
    active_prompt_versions = resolve_active_prompts()
    effective_now = now_utc or datetime.now(tz=UTC)

    run_name = build_backtest_run_name(
        dataset_label=dataset_label,
        model_label=model_label,
        prefix=prefix,
        prompt_versions=active_prompt_versions,
        now_utc=effective_now,
    )
    prompt_metadata = {
        prompt_key: {
            "version": info.version,
            "checksum": info.checksum,
        }
        for prompt_key, info in sorted(active_prompt_versions.items())
    }

    return {
        "run_name": run_name,
        "dataset_label": dataset_label,
        "model_label": model_label,
        "generated_at": effective_now.isoformat(),
        "prompt_versions": prompt_metadata,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Evaluator utilities for backtest naming and metadata",
    )
    subparsers = parser.add_subparsers(dest="command", required=False)

    run_name_parser = subparsers.add_parser(
        "run-name",
        help="Generate a backtest run name that includes prompt versions",
    )
    run_name_parser.add_argument(
        "--dataset-label", required=True, help="Dataset identifier"
    )
    run_name_parser.add_argument(
        "--model-label", required=True, help="Model identifier"
    )
    run_name_parser.add_argument(
        "--prefix",
        default=DEFAULT_BACKTEST_PREFIX,
        help="Optional run name prefix",
    )

    metadata_parser = subparsers.add_parser(
        "metadata",
        help="Generate backtest metadata payload including prompt versions",
    )
    metadata_parser.add_argument(
        "--dataset-label", required=True, help="Dataset identifier"
    )
    metadata_parser.add_argument(
        "--model-label", required=True, help="Model identifier"
    )
    metadata_parser.add_argument(
        "--prefix",
        default=DEFAULT_BACKTEST_PREFIX,
        help="Optional run name prefix",
    )

    return parser


def _emit_json(payload: object) -> None:
    json.dump(payload, sys.stdout, indent=_JSON_INDENT)
    sys.stdout.write("\n")


def main(argv: list[str] | None = None) -> None:
    """Run the evaluator CLI."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    command = args.command or "run-name"

    if command == "run-name":
        _emit_json(
            {
                "run_name": build_backtest_run_name(
                    dataset_label=args.dataset_label,
                    model_label=args.model_label,
                    prefix=args.prefix,
                ),
            },
        )
        return

    if command == "metadata":
        _emit_json(
            build_backtest_metadata(
                dataset_label=args.dataset_label,
                model_label=args.model_label,
                prefix=args.prefix,
            ),
        )
        return

    parser.error(f"Unknown command: {command}")


if __name__ == "__main__":
    main()
