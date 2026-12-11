"""License Guardian: PostToolUse dependency-license feedback.

Reruns the repository license policy (``[tool.pip-licenses]``) right after
``uv`` changes the dependency set, so a disallowed license surfaces in the same
turn. Wired through ``.agents/guard/run_hook.py`` from ``.claude/settings.json``
and ``.github/hooks/license-guardian.json``.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from typing import TYPE_CHECKING

from hook_io import (
    append_audit_log,
    command_from,
    cwd_from,
    read_stdin_json,
    tool_input_from,
)

if TYPE_CHECKING:
    from pathlib import Path

_DEFAULT_LOG_DIR = "logs/copilot/license-guardian"
_DEPENDENCY_COMMAND = re.compile(
    r"\buv\s+(?:add|remove|sync|lock)\b|\buv\s+pip\s+(?:install|uninstall)\b",
    re.IGNORECASE,
)
_POLICY_TABLE = "[tool.pip-licenses]"
_PROJECT_SUBDIRECTORIES = (".", "backend")
_LICENSE_CHECK = ("uv", "run", "pip-licenses")


def dependency_change_in(command: str) -> str | None:
    """Extract the ``uv`` invocation that changes dependencies, if any.

    Args:
        command (str): Shell command the agent ran.

    Returns:
        str | None: Matched invocation such as ``uv add``, or ``None``.
    """
    match = _DEPENDENCY_COMMAND.search(command)
    return match.group(0) if match else None


def license_project_for(cwd: Path) -> Path | None:
    """Locate the project whose license policy a dependency change must pass.

    pip-licenses reads its policy only from ``pyproject.toml`` in its working
    directory, so the check runs from the first candidate declaring
    ``[tool.pip-licenses]``: ``cwd`` itself, then ``cwd/backend``.

    Args:
        cwd (Path): Directory the command ran in.

    Returns:
        Path | None: Project directory to check, or ``None`` when no license
            policy is declared.
    """
    for subdirectory in _PROJECT_SUBDIRECTORIES:
        project = cwd / subdirectory
        try:
            manifest = (project / "pyproject.toml").read_text(encoding="utf-8")
        except OSError:
            continue
        if _POLICY_TABLE in manifest:
            return project
    return None


def _audit(outcome: str, detail: str) -> None:
    log_dir = os.environ.get("LICENSE_GUARD_LOG_DIR") or _DEFAULT_LOG_DIR
    append_audit_log(
        log_dir, {"tool": "license-guardian", "outcome": outcome, "reason": detail}
    )


def main() -> int:
    """Run the license policy when the last tool call changed dependencies.

    A policy failure is fed back as ``additionalContext`` JSON (top level for
    Copilot, ``hookSpecificOutput`` for Claude Code) so the hook never needs a
    non-zero exit code.

    Returns:
        int: Process exit code; always ``0``.
    """
    payload = read_stdin_json()
    change = dependency_change_in(command_from(tool_input_from(payload)))
    if change is None:
        return 0
    project = license_project_for(cwd_from(payload))
    if project is None:
        return 0
    result = subprocess.run(  # noqa: S603 - fixed argv, no shell
        _LICENSE_CHECK, cwd=project, capture_output=True, text=True, check=False
    )
    if result.returncode == 0:
        _audit("clean", f"`{change}` passed the dependency license policy")
        return 0
    reason = (
        f"The dependency change from `{change}` fails the repository's "
        f"license policy:\n{(result.stdout + result.stderr).strip()}\n"
        "Replace the package, or add an explicit, documented allow-only/ignore-packages "
        "entry once the license risk has been reviewed."
    )
    _audit("denied", reason)
    output = {
        "additionalContext": reason,
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": reason,
        },
    }
    sys.stdout.write(json.dumps(output, separators=(",", ":")) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
