"""Read unread GitHub notifications."""
import httpx

API_URL = "https://api.github.com/notifications"


async def fetch_unread(token: str, proxy_url: str | None = None,
                       transport: httpx.AsyncBaseTransport | None = None,
                       limit: int = 10) -> list[dict]:
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }
    async with httpx.AsyncClient(proxy=proxy_url, transport=transport, timeout=20) as client:
        response = await client.get(API_URL, headers=headers, params={"per_page": limit})
        response.raise_for_status()
        return response.json()


def format_notifications(items: list[dict],
                         title: str = "Latest unread notifications:") -> str:
    if not items:
        return "No unread GitHub notifications."
    lines = [
        f"• {item['repository']['full_name']}: {item['subject']['title'][:100]} ({item['reason']})"
        for item in items
    ]
    return title + "\n" + "\n".join(lines)