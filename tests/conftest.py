import os
import socket

import pytest
import requests


def pytest_configure():
    os.environ["CREWAI_DISABLE_TELEMETRY"] = "true"
    os.environ["LANGSMITH_TRACING"] = "false"


@pytest.fixture(autouse=True)
def block_live_http(monkeypatch):
    def blocked(*args, **kwargs):
        pytest.fail("Ordinary tests must not make live HTTP requests.")

    monkeypatch.setattr(requests.sessions.Session, "request", blocked)
    def guard_socket(original):
        def connect(sock, address):
            # Windows asyncio uses TCP loopback for its internal socketpair.
            if isinstance(address, tuple) and address[0] in ("127.0.0.1", "::1"):
                return original(sock, address)
            pytest.fail("Ordinary tests must not connect to external network sockets.")

        return connect

    monkeypatch.setattr(socket.socket, "connect", guard_socket(socket.socket.connect))
    monkeypatch.setattr(
        socket.socket, "connect_ex", guard_socket(socket.socket.connect_ex)
    )


@pytest.fixture(autouse=True)
def block_real_credential_reads(monkeypatch):
    """Prevent any test from reading the developer's real stored secret.

    The local Windows credential boundary is tested with fakes only, so the
    installed Windows interface is replaced for every test, mirroring the
    established live-network guard. Nothing is recorded or read.
    """
    try:
        import win32cred
    except (ImportError, AttributeError, OSError):
        return

    def blocked(*args, **kwargs):
        pytest.fail("Ordinary tests must not read real stored credentials.")

    monkeypatch.setattr(win32cred, "CredRead", blocked, raising=False)
    monkeypatch.setattr(win32cred, "CredWrite", blocked, raising=False)
    monkeypatch.setattr(win32cred, "CredDelete", blocked, raising=False)
    monkeypatch.setattr(win32cred, "CredEnumerate", blocked, raising=False)
