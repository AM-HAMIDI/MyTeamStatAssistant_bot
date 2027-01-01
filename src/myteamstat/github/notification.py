"""Read unread GitHub notifications."""
import re

import httpx

from myteamstat.github.client import get_json

REASONS = {
    "assign": "assigned to you",
    "author": "your thread",
    "ci_activity": "workflow finished",
    "comment": "new comment",
    "invitation": "invitation",
    "mention": "you were mentioned",
    "review_requested": "review requested",
    "security_alert": "security alert",
    "state_change": "state changed",
    "subscribed": "watching",
    "team_mention": "team mentioned",
}


async def fetch_unread(token: str, proxy_url: str | None = None,
                       transport: httpx.AsyncBaseTransport | None = None,
                       limit: int = 10) -> list[dict]:
    return await get_json("/notifications", token, proxy_url, transport, per_page=limit)


def web_url(item: dict) -> str:
    """Turn the API address of a notification into one a browser can open."""
    repo = f"https://github.com/{item['repository']['full_name']}"
    match = re.search(r"/(pulls|issues|commits)/(\w+)$", item["subject"].get("url") or "")
    if match:
        kind = {"pulls": "pull", "issues": "issues", "commits": "commit"}[match[1]]
        return f"{repo}/{kind}/{match[2]}"
    return f"{repo}/actions" if item["subject"].get("type") == "CheckSuite" else repo


def format_notifications(items: list[dict],
                         title: str = "Latest unread notifications:") -> str:
    if not items:
        return "No unread GitHub notifications."
    lines = [
        f"• {item['repository']['full_name']}: {item['subject']['title'][:100]} "
        f"({REASONS.get(item['reason'], item['reason'])})\n  {web_url(item)}"
        for item in items
    ]
    return title + "\n" + "\n".join(lines)
