"""Repository invitations waiting for your answer."""
from myteamstat.github.client import GitHub


async def fetch_invitations(github: GitHub) -> list[dict]:
    """Needs the `repo:invite` or `repo` token scope; GitHub answers 404 without it."""
    items = await github.get("/user/repository_invitations")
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
    return "Repository invitations:\n" + "\n".join(lines)
