"""Tests for the local and frozen application entrypoint."""

from __future__ import annotations

import sys

import pytest

from ekko.cli import run_app


@pytest.fixture
def launcher_calls(monkeypatch: pytest.MonkeyPatch) -> dict[str, list[object]]:
    """Recorded browser and uvicorn calls from a frozen launcher on port 8765."""
    calls: dict[str, list[object]] = {"browser": [], "uvicorn": []}

    def record_browser_open(url: str) -> bool:
        calls["browser"].append(url)
        return True

    def record_uvicorn_run(app: str, **kwargs: object) -> None:
        calls["uvicorn"].append((app, kwargs))

    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setenv("EKKO_SERVER__HOST", "127.0.0.1")
    monkeypatch.setenv("EKKO_SERVER__PORT", "8765")
    monkeypatch.setattr(run_app.webbrowser, "open", record_browser_open)
    monkeypatch.setattr(run_app.uvicorn, "run", record_uvicorn_run)
    return calls


@pytest.mark.unit
def test_main_when_frozen_and_browser_disabled_starts_server_without_opening_browser(
    monkeypatch: pytest.MonkeyPatch, launcher_calls: dict[str, list[object]]
) -> None:
    """Skip browser launch for automated frozen-application smoke tests."""
    monkeypatch.setenv("EKKO_SERVER__OPEN_BROWSER", "false")
    monkeypatch.setattr(run_app, "_is_listening", lambda **_: False)

    run_app.main()

    assert launcher_calls["browser"] == []
    assert launcher_calls["uvicorn"] == [
        (
            "ekko.composition.app_factory:create_app",
            {
                "factory": True,
                "host": "127.0.0.1",
                "port": 8765,
                "reload": False,
            },
        )
    ]


@pytest.mark.unit
def test_main_when_instance_already_running_reuses_it_without_second_server(
    monkeypatch: pytest.MonkeyPatch, launcher_calls: dict[str, list[object]]
) -> None:
    """Open the running instance instead of binding a second server."""
    monkeypatch.setenv("EKKO_SERVER__OPEN_BROWSER", "true")
    monkeypatch.setattr(run_app, "_is_listening", lambda **_: True)

    run_app.main()

    assert launcher_calls["uvicorn"] == []
    assert launcher_calls["browser"] == ["http://127.0.0.1:8765"]


@pytest.mark.unit
def test_main_when_bound_to_wildcard_host_probes_loopback(
    monkeypatch: pytest.MonkeyPatch, launcher_calls: dict[str, list[object]]
) -> None:
    """Probe and open loopback because a wildcard bind address is not browsable."""
    probed: list[str] = []

    def record_probe(*, host: str, port: int) -> bool:
        probed.append(f"{host}:{port}")
        return True

    monkeypatch.setenv("EKKO_SERVER__HOST", "0.0.0.0")  # noqa: S104 - probed, never bound
    monkeypatch.setenv("EKKO_SERVER__OPEN_BROWSER", "false")
    monkeypatch.setattr(run_app, "_is_listening", record_probe)

    run_app.main()

    assert probed == ["127.0.0.1:8765"]
    assert launcher_calls["uvicorn"] == []
