"""Audit backend dependencies for known vulnerabilities and license policy.

Both tools come from the pinned ``audit`` dependency group. pip-licenses reads
its allowlist from ``backend/pyproject.toml``, so it runs from ``backend/``.
"""

from pathlib import Path
import subprocess
import tempfile

_BACKEND_PROJECT_DIRECTORY = Path(__file__).resolve().parents[1]

_IGNORED_VULNERABILITIES = (
    # Ignored while upstream transitive dependency graph remains unresolved.
    "GHSA-xf7x-x43h-rpqh",
    # Ignored while upstream transitive dependency graph remains unresolved.
    "PYSEC-2026-311",
)


def _run(*command: str) -> None:
    subprocess.run(
        ["uv", "run", "--no-sync", *command],
        cwd=_BACKEND_PROJECT_DIRECTORY,
        check=True,
    )


def _run_dependency_audit() -> int:
    """Export the locked dependencies, then run pip-audit and pip-licenses.

    Returns:
        int: Exit code; ``1`` when either check fails.
    """
    with tempfile.TemporaryDirectory(prefix="ekko-dependency-audit-") as directory:
        requirements_path = Path(directory) / "requirements.txt"
        ignore_arguments = [
            argument
            for vulnerability in _IGNORED_VULNERABILITIES
            for argument in ("--ignore-vuln", vulnerability)
        ]
        try:
            subprocess.run(
                [
                    "uv",
                    "export",
                    "--project",
                    str(_BACKEND_PROJECT_DIRECTORY),
                    "--all-groups",
                    "--no-hashes",
                    "--locked",
                    "-o",
                    str(requirements_path),
                ],
                check=True,
            )
            _run(
                "pip-audit",
                "-r",
                str(requirements_path),
                "--desc",
                "on",
                "--no-deps",
                "--disable-pip",
                *ignore_arguments,
            )
            _run("pip-licenses", "--summary")
        except subprocess.CalledProcessError:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(_run_dependency_audit())
