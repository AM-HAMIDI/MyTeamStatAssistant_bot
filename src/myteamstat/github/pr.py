"""Lists of pull requests: those sent to you, and your own."""
from datetime import datetime, timedelta, timezone

from myteamstat.github.client import API_URL, GitHub

# How long after it was closed a pull request can still cause an alert
CLOSED_DAYS = 7


async def _search(github: GitHub, query: str, limit: int) -> list[dict]:
    """Newest first. Private repositories need the `repo` token scope."""
    result = await github.get("/search/issues", q=f"is:pr {query}", sort="created", order="desc",
                              per_page=limit)
    return [{
        "id": f"pr:{item['html_url']}",
        "updated_at": item["created_at"],  # one alert per pull request
        "changed_at": item["updated_at"],
        "url": item["html_url"],
        "repo": item["repository_url"].split("/repos/")[1],
        "number": item["number"],
        "title": item["title"],
        "author": (item["user"] or {}).get("login", "ghost"),
    } for item in result["items"]]


async def login(github: GitHub) -> str:
    return (await github.get("/user"))["login"]


async def fetch_incoming(github: GitHub, limit: int = 50) -> list[dict]:
    """Open pull requests that other people sent to repositories you own."""
    me = await login(github)
    return await _search(github, f"is:open user:{me} -author:{me}", limit)


async def fetch_mine(github: GitHub, limit: int = 50) -> list[dict]:
    """Your own open pull requests, in any repository."""
    return await _search(github, f"is:open author:{await login(github)}", limit)


async def fetch_refused(github: GitHub) -> tuple[list[dict], list[dict]]:
    """Your pull requests where changes were requested, and those closed without a merge."""
    me = await login(github)
    since = (datetime.now(timezone.utc) - timedelta(days=CLOSED_DAYS)).strftime("%Y-%m-%d")
    return (await _search(github, f"is:open author:{me} review:changes_requested", 20),
            await _search(github, f"is:closed is:unmerged author:{me} closed:>={since}", 20))


async def add_branches(pr: dict, github: GitHub) -> dict:
    """Search results do not include branch names, so read them separately."""
    data = await github.get(f"/repos/{pr['repo']}/pulls/{pr['number']}")
    return {**pr, "head": data["head"]["label"] or data["head"]["ref"], "base": data["base"]["ref"]}


def api_url(pr: dict) -> str:
    """The address a GitHub notification uses for the same pull request."""
    return f"{API_URL}/repos/{pr['repo']}/pulls/{pr['number']}"


def format_prs(prs: list[dict], title: str = "Open pull requests to your repositories:",
               empty: str = "No open pull requests from other people.") -> str:
    if not prs:
        return empty
    lines = []
    for pr in prs:
        branches = f"\n  {pr['head']} → {pr['base']}" if "base" in pr else ""
        lines.append(f"• {pr['repo']} #{pr['number']}: {pr['title'][:100]} "
                     f"(by {pr['author']}){branches}\n  {pr['url']}")
    return title + "\n" + "\n".join(lines)
