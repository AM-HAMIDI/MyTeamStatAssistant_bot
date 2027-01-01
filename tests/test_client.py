import asyncio

import httpx
import pytest

from myteamstat.github import client


@pytest.mark.parametrize("failures, works", [(client.CONNECT_TRIES - 1, True),
                                             (client.CONNECT_TRIES, False)])
def test_dropped_connections_are_retried(monkeypatch, failures, works):
    monkeypatch.setattr(client, "RETRY_SECONDS", 0)
    calls = []

    def unstable(request):
        calls.append(request)
        if len(calls) <= failures:
            raise httpx.ConnectError("dropped")
        return httpx.Response(200, json={"ok": True})

    request = client.GitHub("abc", transport=httpx.MockTransport(unstable)).get("/user")
    if works:
        assert asyncio.run(request) == {"ok": True}
    else:
        with pytest.raises(httpx.ConnectError):
            asyncio.run(request)


@pytest.mark.parametrize("error, calls_made", [
    (httpx.ConnectError, client.CONNECT_TRIES), (httpx.RemoteProtocolError, 1)])
def test_a_change_is_never_sent_twice(monkeypatch, error, calls_made):
    monkeypatch.setattr(client, "RETRY_SECONDS", 0)
    calls = []

    def unstable(request):
        calls.append(request)
        raise error("dropped")

    github = client.GitHub("abc", transport=httpx.MockTransport(unstable))
    with pytest.raises(error):
        asyncio.run(github.send("POST", "/comments", {"body": "hi"}))
    assert len(calls) == calls_made
