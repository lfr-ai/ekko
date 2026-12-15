"""Tests for the local and frozen application entrypoint."""

from __future__ import annotations

import errno
import socket
import sys
from typing import TYPE_CHECKING, ClassVar

import pytest
import uvicorn

from ekko.cli import run_app

if TYPE_CHECKING:
    from collections.abc import Iterator


class _RecordingServer:
    """Stand-in for ``uvicorn.Server`` that records the sockets it would serve."""

    instances: ClassVar[list[_RecordingServer]] = []

    def __init__(self, config: object):
        self.config = config
        self.sockets: list[socket.socket] = []
        _RecordingServer.instances.append(self)

    def run(self, sockets: list[socket.socket]) -> None:
        self.sockets = sockets


@pytest.fixture
def free_port() -> int:
    """Ephemeral loopback port that is free when the test starts."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


@pytest.fixture
def browser_urls(
    monkeypatch: pytest.MonkeyPatch, free_port: int
) -> Iterator[list[str]]:
    """URLs a frozen launcher on ``free_port`` would open, with uvicorn stubbed."""
    urls: list[str] = []

    def record_browser_open(url: str) -> bool:
        urls.append(url)
        return True

    _RecordingServer.instances.clear()
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setenv("EKKO_SERVER__HOST", "127.0.0.1")
    monkeypatch.setenv("EKKO_SERVER__PORT", str(free_port))
    monkeypatch.setattr(run_app.webbrowser, "open", record_browser_open)
    monkeypatch.setattr(run_app.uvicorn, "Server", _RecordingServer)
    yield urls
    for server in _RecordingServer.instances:
        for listener in server.sockets:
            listener.close()


@pytest.mark.unit
def test_main_when_port_free_serves_on_claimed_socket_without_browser(
    monkeypatch: pytest.MonkeyPatch, browser_urls: list[str], free_port: int
) -> None:
    """Hand uvicorn the already-claimed port and skip the browser when disabled."""
    monkeypatch.setenv("EKKO_SERVER__OPEN_BROWSER", "false")

    run_app.main()

    (server,) = _RecordingServer.instances
    (listener,) = server.sockets
    assert listener.getsockname() == ("127.0.0.1", free_port)
    assert browser_urls == []


@pytest.mark.unit
def test_main_when_instance_already_running_reuses_it_without_second_server(
    monkeypatch: pytest.MonkeyPatch, browser_urls: list[str], free_port: int
) -> None:
    """Open the running instance instead of starting a second server."""
    monkeypatch.setenv("EKKO_SERVER__OPEN_BROWSER", "true")

    with run_app._claim_port(host="127.0.0.1", port=free_port):
        run_app.main()

    assert _RecordingServer.instances == []
    assert browser_urls == [f"http://127.0.0.1:{free_port}"]


@pytest.mark.unit
def test_claim_port_when_already_claimed_rejects_second_claim(free_port: int) -> None:
    """Make the claim exclusive so racing launches cannot both serve the port."""
    with (
        run_app._claim_port(host="127.0.0.1", port=free_port),
        pytest.raises(OSError, match=rf"\b{errno.EADDRINUSE}\b"),
    ):
        run_app._claim_port(host="127.0.0.1", port=free_port)


@pytest.mark.unit
def test_main_when_port_taken_but_nothing_listens_raises(
    monkeypatch: pytest.MonkeyPatch, browser_urls: list[str]
) -> None:
    """Surface bind failures, such as a reserved port, that are not a running instance."""

    def refuse_claim(**_: object) -> socket.socket:
        raise PermissionError

    monkeypatch.setattr(run_app, "_claim_port", refuse_claim)
    monkeypatch.setattr(run_app, "_is_listening", lambda **_: False)

    with pytest.raises(PermissionError):
        run_app.main()

    assert browser_urls == []


@pytest.mark.unit
def test_main_when_bound_to_wildcard_host_probes_loopback(
    monkeypatch: pytest.MonkeyPatch, browser_urls: list[str], free_port: int
) -> None:
    """Probe and open loopback because a wildcard bind address is not browsable."""
    probed: list[str] = []

    def refuse_claim(**_: object) -> socket.socket:
        raise OSError

    def record_probe(*, host: str, port: int) -> bool:
        probed.append(f"{host}:{port}")
        return True

    monkeypatch.setenv("EKKO_SERVER__HOST", "0.0.0.0")  # noqa: S104 - probed, never bound
    monkeypatch.setattr(run_app, "_claim_port", refuse_claim)
    monkeypatch.setattr(run_app, "_is_listening", record_probe)

    run_app.main()

    assert probed == [f"127.0.0.1:{free_port}"]
    assert browser_urls == [f"http://127.0.0.1:{free_port}"]


@pytest.mark.unit
def test_open_browser_when_started_opens_once_server_has_started(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Open the browser only after uvicorn reports the app has started."""
    opened: list[str] = []
    monkeypatch.setattr(run_app.webbrowser, "open", opened.append)
    server = uvicorn.Server(uvicorn.Config(run_app._APP_FACTORY, factory=True))
    server.started = True

    run_app._open_browser_when_started(server=server, url="http://127.0.0.1:1")

    assert opened == ["http://127.0.0.1:1"]


@pytest.mark.unit
@pytest.mark.parametrize(
    ("command", "handler"),
    [("audio-server", "_run_audio_server"), ("device-probe", "_run_device_probe")],
)
def test_internal_audio_modes_bypass_application_launch(
    command: str, handler: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Frozen child processes never claim the main application's HTTP port."""
    called: list[str] = []
    monkeypatch.setattr(sys, "argv", ["ekko.exe", command])
    monkeypatch.setattr(run_app, handler, lambda: called.append(command))

    def forbid_config() -> None:
        pytest.fail("Internal audio mode attempted to start the web application")

    monkeypatch.setattr(run_app, "get_config", forbid_config)
    run_app.main()
    assert called == [command]
