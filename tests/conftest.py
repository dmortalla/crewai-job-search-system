import pytest
import requests


@pytest.fixture(autouse=True)
def block_live_http(monkeypatch):
    def blocked(*args, **kwargs):
        pytest.fail("Ordinary tests must not make live HTTP requests.")

    monkeypatch.setattr(requests.sessions.Session, "request", blocked)
