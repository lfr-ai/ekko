#!/usr/bin/env zsh

# Runs once after the workspace is mounted into a newly created container.
setopt err_exit no_unset pipe_fail

echo "Installing backend and frontend dependencies..."
task install

echo "Installing the Playwright Chromium browser with system dependencies..."
(cd frontend && bunx playwright install --with-deps chromium)

echo "Verifying development toolchain..."
uv --version
task --version
node --version
bun --version
