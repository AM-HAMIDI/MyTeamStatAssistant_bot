"""Repository invitations waiting for your answer."""
import httpx

from myteamstat.github.client import get_json


async def fetch_invitations(token: str, proxy_url: str | None = None,
                            transport: httpx.AsyncBaseTransport | None = None) -> list[dict]:
    """Needs the `repo:invite` or `repo` token scope; GitHub answers 404 without it."""
    items = await get_json("/user/repository_invitations", token, proxy_url, transport)
    return [{
        "id": f"invite:{item['id']}",
        "updated_at": item["created_at"],
        "repo": item["repository"]["full_name"],
        "inviter": (item.get("inviter") or {}).get("login", "someone"),
        "url": item["html_url"],
    } for item in items]


def format_invitations(items: list[dict]) -> str:
    lines = [f"• {item['inviter']} invited you to {item['repo']}\n  {item['url']}"
             for item in items]
    return "New repository invitations:\n" + "\n".join(lines)
