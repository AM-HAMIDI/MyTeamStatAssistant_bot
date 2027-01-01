"""One place for GitHub API requests."""
import asyncio

import httpx

API_URL = "https://api.github.com"
CONNECT_TRIES = 4
RETRY_SECONDS = 1


async def get_json(path: str, token: str, proxy_url: str | None = None,
                   transport: httpx.AsyncBaseTransport | None = None, **params):
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }
    async with httpx.AsyncClient(proxy=proxy_url, transport=transport, timeout=20) as client:
        for left in reversed(range(CONNECT_TRIES)):
            try:
                response = await client.get(API_URL + path, headers=headers, params=params)
                break
            except (httpx.ConnectError, httpx.RemoteProtocolError):  # common with an unstable proxy
                if not left:
                    raise
                await asyncio.sleep(RETRY_SECONDS)
        response.raise_for_status()
        return response.json()
