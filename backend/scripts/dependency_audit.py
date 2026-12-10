"""Run dependency vulnerability audit for the backend."""

from pathlib import Path
import subprocess
import tempfile

_BACKEND_PROJECT_DIRECTORY = Path(__file__).resolve().parents[1]

_PIP_AUDIT = "pip-audit"
_IGNORED_VULNERABILITIES = (
    # Ignored while upstream transitive dependency graph remains unresolved.
    "GHSA-xf7x-x43h-rpqh",
    # Ignored while upstream transitive dependency graph remains unresolved.
    "PYSEC-2026-311",
)


def _run_dependency_audit() -> int:
    """Export dependencies and run 'pip-audit'.

    Returns:
        int: Exit code.
    """
    with tempfile.TemporaryDirectory(
        prefix="ekko-dependency-audit-"
    ) as temporary_directory:
        requirements_path = Path(temporary_directory) / "requirements.txt"
        pip_audit_command = [
            "uv",
            "run",
            "--with",
            _PIP_AUDIT,
            "pip-audit",
            "-r",
            str(requirements_path),
            "--desc",
            "on",
            "--no-deps",
            "--disable-pip",
            *[
                arg
                for vulnerability in _IGNORED_VULNERABILITIES
                for arg in ("--ignore-vuln", vulnerability)
            ],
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
                    "--frozen",
                    "-o",
                    str(requirements_path),
                ],
                check=True,
                shell=False,
            )
            subprocess.run(pip_audit_command, check=True, shell=False)
        except subprocess.CalledProcessError:
            return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(_run_dependency_audit())
