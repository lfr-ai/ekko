"""Fail-open launcher for every agent hook.

Copilot denies every tool call when a ``preToolUse`` command hook crashes or
exits non-zero, so a broken guard file must never brick the agent. The launcher
imports the named hook and runs it; deliberate denials (exit ``2`` or a JSON
deny) pass through, while crashes, import errors, and syntax errors are logged
to stderr and exit ``0`` so the normal permission flow applies.

Usage: ``uv run --no-project --quiet --python 3.14 python .agents/guard/run_hook.py <hook>``
"""

from __future__ import annotations

import importlib
import logging
from pathlib import Path
import sys

_HOOKS = frozenset({"license_guardian", "session_context", "tool_guardian"})
_ALLOW_EXIT_CODE = 0

logger = logging.getLogger("agent_hooks")


def main(argv: list[str]) -> int:
    """Run the named hook, failing open on any unexpected error.

    Args:
        argv (list[str]): Command-line arguments; the first is the hook name.

    Returns:
        int: The hook's exit code, or ``0`` when the hook could not run.
    """
    name = argv[0] if argv else ""
    if name not in _HOOKS:
        logger.error("Unknown hook %r; allowed: %s", name, ", ".join(sorted(_HOOKS)))
        return _ALLOW_EXIT_CODE
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        return importlib.import_module(name).main()
    except Exception:
        logger.exception("Hook %s crashed; failing open", name)
        return _ALLOW_EXIT_CODE


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, stream=sys.stderr)
    sys.exit(main(sys.argv[1:]))
