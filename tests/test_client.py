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

    request = client.get_json("/user", "abc", transport=httpx.MockTransport(unstable))
    if works:
        assert asyncio.run(request) == {"ok": True}
    else:
        with pytest.raises(httpx.ConnectError):
            asyncio.run(request)
