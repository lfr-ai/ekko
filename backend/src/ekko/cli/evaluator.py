"""Evaluator utilities for reproducible backtest naming and metadata."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
import json
import re
import sys
from typing import TYPE_CHECKING

from ekko.composition.container import Container
from ekko.config.base import get_config
from ekko.core.enums import Prompt
from ekko.core.exceptions import EkkoError

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from ekko.core.value_objects import ResolvedPrompt

_DEFAULT_BACKTEST_PREFIX = "backtest"
_MAX_SEGMENT_LENGTH = 48
_JSON_INDENT = 2
_MAX_RUN_NAME_LENGTH = 180
_EXIT_FAILURE = 1
_TIMESTAMP_FORMAT = "%Y%m%d-%H%M%S"
_INVALID_SLUG_PATTERN = re.compile(r"[^a-z0-9]+")

_PROMPT_ALIASES = {
    Prompt.SUMMARY_CHUNKS: "sum",
    Prompt.SUMMARIZER_SYSTEM: "sys",
}
_NO_PROMPTS_SEGMENT = "noprompts"


@dataclass(frozen=True, kw_only=True, slots=True)
class PromptVersion:
    """Version and content checksum of one resolved prompt."""

    version: str
    checksum: str


@dataclass(frozen=True, kw_only=True, slots=True)
class BacktestMetadata:
    """Backtest run metadata with prompt version traceability."""

    run_name: str
    dataset_label: str
    model_label: str
    generated_at: str
    prompt_versions: dict[Prompt, PromptVersion]


def resolve_active_prompts() -> dict[Prompt, ResolvedPrompt]:
    """Resolve every prompt through the configured prompt source.

    Returns:
        dict[Prompt, ResolvedPrompt]: Resolved prompt per prompt identifier.

    Raises:
        PromptError: If a prompt cannot be resolved from its source.
    """
    client = Container(settings=get_config()).prompt_client
    return {prompt: client.resolve(prompt) for prompt in Prompt}


def _slugify(*, value: str, fallback: str) -> str:
    lowered = value.strip().lower()
    normalized = _INVALID_SLUG_PATTERN.sub("-", lowered).strip("-")
    return (normalized or fallback)[:_MAX_SEGMENT_LENGTH]


def _build_prompt_version_segment(
    *, prompt_versions: Mapping[Prompt, ResolvedPrompt]
) -> str:
    if not prompt_versions:
        return _NO_PROMPTS_SEGMENT

    segments = [
        _slugify(value=_PROMPT_ALIASES.get(prompt, prompt.value), fallback="prompt")
        + _slugify(value=resolved.version, fallback="source")
        for prompt, resolved in sorted(prompt_versions.items())
    ]
    return ".".join(segments)


def build_backtest_run_name(
    *,
    dataset_label: str,
    model_label: str,
    prefix: str = _DEFAULT_BACKTEST_PREFIX,
    prompt_versions: Mapping[Prompt, ResolvedPrompt] | None = None,
    now_utc: datetime | None = None,
) -> str:
    """Build a deterministic, prompt-version-aware backtest run name."""
    active_prompt_versions = (
        resolve_active_prompts() if prompt_versions is None else prompt_versions
    )
    timestamp = (now_utc or datetime.now(tz=UTC)).strftime(_TIMESTAMP_FORMAT)

    segments = [
        _slugify(value=prefix, fallback=_DEFAULT_BACKTEST_PREFIX),
        _slugify(value=dataset_label, fallback="dataset"),
        _slugify(value=model_label, fallback="model"),
        _build_prompt_version_segment(prompt_versions=active_prompt_versions),
        timestamp,
    ]
    return "-".join(segments)[:_MAX_RUN_NAME_LENGTH]


def build_backtest_metadata(
    *,
    dataset_label: str,
    model_label: str,
    prefix: str = _DEFAULT_BACKTEST_PREFIX,
    now_utc: datetime | None = None,
) -> BacktestMetadata:
    """Build structured backtest metadata with prompt version traceability."""
    active_prompt_versions = resolve_active_prompts()
    effective_now = now_utc or datetime.now(tz=UTC)

    return BacktestMetadata(
        run_name=build_backtest_run_name(
            dataset_label=dataset_label,
            model_label=model_label,
            prefix=prefix,
            prompt_versions=active_prompt_versions,
            now_utc=effective_now,
        ),
        dataset_label=dataset_label,
        model_label=model_label,
        generated_at=effective_now.isoformat(),
        prompt_versions={
            prompt: PromptVersion(version=resolved.version, checksum=resolved.checksum)
            for prompt, resolved in sorted(active_prompt_versions.items())
        },
    )


def _emit_run_name(args: argparse.Namespace) -> None:
    run_name = build_backtest_run_name(
        dataset_label=args.dataset_label,
        model_label=args.model_label,
        prefix=args.prefix,
    )
    _emit_json({"run_name": run_name})


def _emit_metadata(args: argparse.Namespace) -> None:
    metadata = build_backtest_metadata(
        dataset_label=args.dataset_label,
        model_label=args.model_label,
        prefix=args.prefix,
    )
    _emit_json(asdict(metadata))


def _build_parser() -> argparse.ArgumentParser:
    labels = argparse.ArgumentParser(add_help=False)
    labels.add_argument("--dataset-label", required=True, help="Dataset identifier")
    labels.add_argument("--model-label", required=True, help="Model identifier")
    labels.add_argument(
        "--prefix", default=_DEFAULT_BACKTEST_PREFIX, help="Optional run name prefix"
    )

    parser = argparse.ArgumentParser(
        description="Evaluator utilities for backtest naming and metadata",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser(
        "run-name",
        parents=[labels],
        help="Generate a backtest run name that includes prompt versions",
    ).set_defaults(handler=_emit_run_name)
    subparsers.add_parser(
        "metadata",
        parents=[labels],
        help="Generate backtest metadata payload including prompt versions",
    ).set_defaults(handler=_emit_metadata)
    return parser


def _emit_json(payload: object) -> None:
    json.dump(payload, sys.stdout, indent=_JSON_INDENT)
    sys.stdout.write("\n")


def main(argv: list[str] | None = None) -> None:
    """Run the evaluator CLI with ``argv``, defaulting to ``sys.argv``.

    Domain failures exit with status 1 and a one-line error instead of a traceback.
    """
    parser = _build_parser()
    args = parser.parse_args(argv)
    handler: Callable[[argparse.Namespace], None] = args.handler
    try:
        handler(args)
    except EkkoError as exc:
        parser.exit(_EXIT_FAILURE, f"{parser.prog}: error: {exc}\n")


if __name__ == "__main__":
    main()
