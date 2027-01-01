"""One place for GitHub API requests."""
import asyncio
from dataclasses import dataclass

import httpx

API_URL = "https://api.github.com"
CONNECT_TRIES = 4
RETRY_SECONDS = 1


@dataclass(frozen=True)
class GitHub:
    token: str
    proxy_url: str | None = None
    transport: httpx.AsyncBaseTransport | None = None

    async def get(self, path: str, **params):
        # Reading twice is harmless, so also retry when the answer got lost
        return await self._request("GET", path, (httpx.ConnectError, httpx.RemoteProtocolError),
                                   params=params)

    async def send(self, method: str, path: str, body: dict):
        """Change something. Retried only when the request cannot have arrived."""
        return await self._request(method, path, (httpx.ConnectError,), json=body)

    async def _request(self, method: str, path: str, retry_on: tuple, **options):
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github+json",
        }
        async with httpx.AsyncClient(proxy=self.proxy_url, transport=self.transport,
                                     timeout=20) as client:
            for left in reversed(range(CONNECT_TRIES)):
                try:
                    response = await client.request(
                        method, API_URL + path, headers=headers, **options)
                    break
                except retry_on:  # common with an unstable proxy
                    if not left:
                        raise
                    await asyncio.sleep(RETRY_SECONDS)
            response.raise_for_status()
            return response.json()


def problem(error: httpx.HTTPError) -> str:
    """A failed request in words that say what to do."""
    if not isinstance(error, httpx.HTTPStatusError):
        return "Could not reach GitHub. Check your network or proxy."
    status = error.response.status_code
    if status == 401:
        return "GitHub rejected your token. Check GITHUB_PAT."
    try:
        reason = str(error.response.json().get("message", ""))[:200]
    except (ValueError, AttributeError):
        reason = ""
    if status in (403, 404) and "rate limit" not in reason.lower():
        return (f"GitHub refused this ({status}: {reason}). Your token may need the "
                "public_repo scope, or repo for private repositories.")
    return f"GitHub answered {status}: {reason}"
