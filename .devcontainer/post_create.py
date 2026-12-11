"""Install dependencies once after the workspace is mounted into a new container."""

import subprocess

_STEPS = (
    ("Installing backend and frontend dependencies...", ["task", "bootstrap"]),
    (
        "Installing the Playwright Chromium browser with system dependencies...",
        ["bunx", "playwright", "install", "--with-deps", "chromium"],
    ),
)
_TOOL_VERSIONS = (
    ["uv", "--version"],
    ["task", "--version"],
    ["node", "--version"],
    ["bun", "--version"],
)


def main() -> None:
    """Install dependencies and print the toolchain versions."""
    for message, argv in _STEPS:
        print(message, flush=True)
        cwd = "frontend" if argv[0] == "bunx" else None
        subprocess.run(argv, check=True, cwd=cwd)

    print("Verifying development toolchain...", flush=True)
    for argv in _TOOL_VERSIONS:
        subprocess.run(argv, check=True)


if __name__ == "__main__":
    main()
