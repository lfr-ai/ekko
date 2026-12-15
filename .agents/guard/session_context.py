"""Session Start: verify the agent-context entry files and report the workspace.

Wired through ``.agents/guard/run_hook.py`` from ``.claude/settings.json`` and
``.github/hooks/session-context.json``.
Never blocks the session: missing files become context for the agent, and
malformed stdin falls back to the process working directory.
"""

from __future__ import annotations

import json
import sys
from typing import TYPE_CHECKING

from hook_io import cwd_from, read_stdin_json

if TYPE_CHECKING:
    from pathlib import Path

_CONTEXT_FILES = ("AGENTS.md", "PROJECT.md", "llms.txt")


def build_context(cwd: Path) -> str:
    """Describe the active workspace and any missing agent entry files.

    Args:
        cwd (Path): Session working directory.

    Returns:
        str: Additional context for the agent session.
    """
    missing = [name for name in _CONTEXT_FILES if not (cwd / name).exists()]
    lines = [
        f"Active workspace: {cwd}",
        f"Agent entry points: {', '.join(_CONTEXT_FILES)}.",
    ]
    if missing:
        lines.append(f"Missing agent context files: {', '.join(missing)}.")
    return "\n".join(lines)


def main() -> int:
    """Emit SessionStart additional context.

    Returns:
        int: Always ``0``; this hook never blocks a session.
    """
    context = build_context(cwd_from(read_stdin_json()))
    output = {
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": context,
        }
    }
    sys.stdout.write(json.dumps(output, separators=(",", ":")) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
