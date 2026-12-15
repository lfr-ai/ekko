"""Regression tests for hook launching across Copilot and Claude payloads."""

from __future__ import annotations

import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import hook_io
import license_guardian
from run_hook import main as run_hook
from tool_guardian import evaluate

_GIT_DENIAL = "Git commands are disabled for agents in this repository."
_REPO_ROOT = Path(__file__).resolve().parents[3]
_MISSING_RUNTIME = "ekko-missing-runtime"
_LICENSE_POLICY = '[tool.pip-licenses]\nallow-only = "MIT"\n'


def _configured_hook_commands() -> list[str]:
    sources = [_REPO_ROOT / ".claude/settings.json"]
    sources.extend(sorted((_REPO_ROOT / ".github/hooks").glob("*.json")))
    return [
        handler["command"]
        for source in sources
        for groups in json.loads(source.read_text(encoding="utf-8"))["hooks"].values()
        for group in groups
        for handler in group.get("hooks", [group])
    ]


def _platform_shell() -> list[str]:
    if os.name == "nt":
        return [shutil.which("pwsh") or "powershell", "-NoProfile", "-Command"]
    return ["bash", "-c"]


@pytest.mark.unit
@pytest.mark.parametrize(
    "payload",
    [
        {"toolName": "bash", "toolArgs": json.dumps({"command": "git push"})},
        {"tool_name": "Bash", "tool_input": {"command": "git push"}},
    ],
)
def test_git_push_is_denied_for_both_payload_shapes(payload: dict[str, object]) -> None:
    """Deny Git for Copilot JSON-string ``toolArgs`` and Claude ``tool_input``."""
    assert evaluate(payload) == (False, _GIT_DENIAL)


@pytest.mark.unit
def test_tool_without_arguments_is_allowed() -> None:
    """Allow a tool call whose payload carries no arguments."""
    assert evaluate({"toolName": "report_intent"}) == (False, None)


@pytest.mark.unit
def test_launcher_fails_open_when_a_hook_crashes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Exit ``0`` instead of erroring so Copilot never blocks every tool."""

    def crash(_name: str) -> object:
        msg = "broken hook"
        raise SyntaxError(msg)

    monkeypatch.setattr("run_hook.importlib.import_module", crash)

    assert run_hook(["tool_guardian"]) == 0


@pytest.mark.unit
def test_launcher_ignores_unknown_hooks() -> None:
    """Exit ``0`` for a hook name outside the allowlist."""
    assert run_hook(["not_a_hook"]) == 0


@pytest.mark.unit
@pytest.mark.parametrize("command", _configured_hook_commands())
def test_configured_hook_fails_open_without_runtime(command: str) -> None:
    """Exit ``0`` through the shell even when ``uv``/Python cannot start."""
    broken = command.replace("uv ", f"{_MISSING_RUNTIME} ", 1)
    assert broken != command

    result = subprocess.run(  # noqa: S603 - fixed test argv
        [*_platform_shell(), broken],
        cwd=_REPO_ROOT,
        input="{}",
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0


@pytest.mark.unit
def test_license_failure_is_fed_back_without_nonzero_exit(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    """Report a license violation as ``additionalContext`` and exit ``0``."""
    (tmp_path / "pyproject.toml").write_text(_LICENSE_POLICY, encoding="utf-8")
    payload = {"cwd": str(tmp_path), "tool_input": {"command": "uv add gpl-pkg"}}
    failing = subprocess.CompletedProcess(
        args=(), returncode=1, stdout="GPL", stderr=""
    )
    stdin = io.TextIOWrapper(io.BytesIO(json.dumps(payload).encode()))
    monkeypatch.setattr(sys, "stdin", stdin)
    monkeypatch.setattr(license_guardian.subprocess, "run", lambda *_a, **_k: failing)
    monkeypatch.setenv("LICENSE_GUARD_LOG_DIR", str(tmp_path))

    assert license_guardian.main() == 0
    output = json.loads(capsys.readouterr().out)
    assert "GPL" in output["additionalContext"]
    assert (
        output["hookSpecificOutput"]["additionalContext"] == output["additionalContext"]
    )


@pytest.mark.unit
@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("cd backend && uv add httpx --dev", "uv add"),
        ("uv pip install rich", "uv pip install"),
        ("uv run pytest", None),
    ],
)
def test_dependency_change_is_extracted_from_the_command(
    command: str, expected: str | None
) -> None:
    """Match only the ``uv`` invocation that changes dependencies."""
    assert license_guardian.dependency_change_in(command) == expected


@pytest.mark.unit
@pytest.mark.parametrize(
    ("policy_location", "expected"),
    [("backend", "backend"), (".", "."), (None, None)],
)
def test_license_project_is_resolved_from_the_declared_policy(
    tmp_path: Path, policy_location: str | None, expected: str | None
) -> None:
    """Run the check from the directory declaring the policy."""
    if policy_location is not None:
        project = tmp_path / policy_location
        project.mkdir(exist_ok=True)
        (project / "pyproject.toml").write_text(_LICENSE_POLICY, encoding="utf-8")

    resolved = license_guardian.license_project_for(tmp_path)

    assert resolved == (None if expected is None else tmp_path / expected)


@pytest.mark.unit
def test_audit_log_rolls_over_at_the_size_cap(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Move a full ``guard.log`` to ``guard.log.1`` before appending."""
    monkeypatch.setattr(hook_io, "_MAX_LOG_BYTES", 10)
    (tmp_path / "guard.log").write_text("x" * 10, encoding="utf-8")

    hook_io.append_audit_log(str(tmp_path), {"outcome": "clean"})

    assert (tmp_path / "guard.log.1").read_text(encoding="utf-8") == "x" * 10
    assert '"outcome": "clean"' in (tmp_path / "guard.log").read_text(encoding="utf-8")
