"""CLI for inspecting active prompts and publishing templates to Langfuse.

Usage::

    uv run python -m ekko.cli.prompts show
    uv run python -m ekko.cli.prompts push --label development --message "Tighten summary tone"
"""

from __future__ import annotations

import argparse
import json
import sys

from ekko.ai.prompts import FilesystemPromptClient
from ekko.ai.prompts.langfuse_prompt_client import LangfusePromptClient
from ekko.composition.container import Container
from ekko.config.base import get_config
from ekko.core.enums import Prompt
from ekko.core.exceptions import EkkoError

_JSON_INDENT = 2
_EXIT_FAILURE = 1


def _emit_json(payload: object) -> None:
    json.dump(payload, sys.stdout, indent=_JSON_INDENT)
    sys.stdout.write("\n")


def _show() -> None:
    client = Container(settings=get_config()).prompt_client
    resolved = {prompt.value: client.resolve(prompt) for prompt in Prompt}
    _emit_json(
        {
            "selector": client.selector,
            "prompts": {
                key: {"version": item.version, "checksum": item.checksum}
                for key, item in resolved.items()
            },
        },
    )


def _push(
    *, labels: list[str], message: str | None, parser: argparse.ArgumentParser
) -> None:
    config = get_config()
    if config.langfuse.public_key is None or config.langfuse.secret_key is None:
        parser.error(
            "Set EKKO_LANGFUSE__PUBLIC_KEY and EKKO_LANGFUSE__SECRET_KEY to publish prompts."
        )

    langfuse = LangfusePromptClient.from_config(config)
    templates = FilesystemPromptClient()
    published = {
        prompt.value: langfuse.publish(
            prompt=prompt,
            text=templates.resolve(prompt).text,
            labels=labels,
            commit_message=message,
        )
        for prompt in Prompt
    }
    _emit_json({"labels": labels, "versions": published})


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Prompt management")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser(
        "show",
        help="Show the resolved version of every prompt for the configured source",
    ).set_defaults(handler=lambda _args: _show())
    push_parser = subparsers.add_parser(
        "push", help="Publish bundled templates to Langfuse as new versions"
    )
    push_parser.add_argument(
        "--label",
        action="append",
        default=[],
        dest="labels",
        help="Label to assign to the published versions (repeatable), for example development",
    )
    push_parser.add_argument(
        "--message", help="Commit message recorded in the Langfuse version history"
    )
    push_parser.set_defaults(
        handler=lambda args: _push(
            labels=args.labels, message=args.message, parser=push_parser
        )
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run the prompt management CLI with ``argv``, defaulting to ``sys.argv``.

    Domain failures exit with status 1 and a one-line error instead of a traceback.
    """
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        args.handler(args)
    except EkkoError as exc:
        parser.exit(_EXIT_FAILURE, f"{parser.prog}: error: {exc}\n")


if __name__ == "__main__":
    main()
