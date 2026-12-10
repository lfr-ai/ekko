"""License Guardian: PostToolUse dependency-license feedback.

Reruns the repository license policy right after ``uv`` or ``bun`` changes the
dependency set, so a disallowed license surfaces in the same turn. Wired through
``.agents/guard/run_hook.py`` from ``.claude/settings.json`` and
``.github/hooks/license-guardian.json``.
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
    is_object,
    read_stdin_json,
    tool_input_from,
)

if TYPE_CHECKING:
    from pathlib import Path

_DEFAULT_LOG_DIR = "logs/copilot/tool-guardian"
_UV_DEPENDENCY_COMMAND = re.compile(
    r"\buv\s+(?:add|remove|sync|lock)\b|\buv\s+pip\s+(?:install|uninstall)\b",
    re.IGNORECASE,
)
_BUN_DEPENDENCY_COMMAND = re.compile(
    r"\bbun\s+(?:add|install|remove|update)\b", re.IGNORECASE
)
_UV_LICENSE_CHECK = ("uv", "run", "--with", "pip-licenses", "pip-licenses")
_BUN_LICENSE_CHECK = ("bun", "run", "license:check")


def _has_bun_license_script(cwd: Path) -> bool:
    try:
        manifest: object = json.loads(
            (cwd / "package.json").read_text(encoding="utf-8")
        )
    except OSError, json.JSONDecodeError:
        return False
    scripts = manifest.get("scripts") if is_object(manifest) else None
    return is_object(scripts) and isinstance(scripts.get("license:check"), str)


def license_check_for(command: str, cwd: Path) -> tuple[str, ...] | None:
    """Select the license check matching a dependency-changing command.

    Args:
        command (str): Shell command the agent ran.
        cwd (Path): Directory the command ran in.

    Returns:
        tuple[str, ...] | None: License-check argv, or ``None`` when the
            command does not change dependencies.
    """
    if _UV_DEPENDENCY_COMMAND.search(command):
        return _UV_LICENSE_CHECK
    if _BUN_DEPENDENCY_COMMAND.search(command) and _has_bun_license_script(cwd):
        return _BUN_LICENSE_CHECK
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
    command = command_from(tool_input_from(payload))
    cwd = cwd_from(payload)
    check = license_check_for(command, cwd)
    if check is None:
        return 0
    result = subprocess.run(  # noqa: S603 - fixed argv, no shell
        check, cwd=cwd, capture_output=True, text=True, check=False
    )
    if result.returncode == 0:
        _audit("clean", f"{check[0]}: {command} passed the dependency license policy")
        return 0
    reason = (
        f"The dependency change from `{command}` fails the repository's {check[0]} "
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
