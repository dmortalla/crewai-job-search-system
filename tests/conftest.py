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
