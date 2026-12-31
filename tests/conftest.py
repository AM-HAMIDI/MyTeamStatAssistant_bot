import pytest


@pytest.fixture(autouse=True)
def no_system_proxy(monkeypatch):
    """Keep tests independent of the proxy variables in your shell."""
    for name in ("ALL_PROXY", "HTTP_PROXY", "HTTPS_PROXY"):
        monkeypatch.delenv(name, raising=False)
        monkeypatch.delenv(name.lower(), raising=False)
