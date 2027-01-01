"""Open pull requests that other people sent to repositories you own."""
import httpx

from myteamstat.github.client import API_URL, get_json


async def fetch_incoming(token: str, proxy_url: str | None = None,
                         transport: httpx.AsyncBaseTransport | None = None,
                         limit: int = 50) -> list[dict]:
    """Newest first. Private repositories need the `repo` token scope."""
    login = (await get_json("/user", token, proxy_url, transport))["login"]
    result = await get_json(
        "/search/issues", token, proxy_url, transport,
        q=f"is:pr is:open user:{login} -author:{login}",
        sort="created", order="desc", per_page=limit)
    return [{
        "id": f"pr:{item['html_url']}",
        "updated_at": item["created_at"],  # one alert per pull request
        "url": item["html_url"],
        "repo": item["repository_url"].split("/repos/")[1],
        "number": item["number"],
        "title": item["title"],
        "author": item["user"]["login"],
    } for item in result["items"]]


async def add_branches(pr: dict, token: str, proxy_url: str | None = None,
                       transport: httpx.AsyncBaseTransport | None = None) -> dict:
    """Search results do not include branch names, so read them separately."""
    data = await get_json(f"/repos/{pr['repo']}/pulls/{pr['number']}", token, proxy_url, transport)
    return {**pr, "head": data["head"]["label"] or data["head"]["ref"], "base": data["base"]["ref"]}


def api_url(pr: dict) -> str:
    """The address a GitHub notification uses for the same pull request."""
    return f"{API_URL}/repos/{pr['repo']}/pulls/{pr['number']}"


def format_prs(prs: list[dict], title: str = "Open pull requests to your repositories:") -> str:
    if not prs:
        return "No open pull requests from other people."
    lines = []
    for pr in prs:
        branches = f"\n  {pr['head']} → {pr['base']}" if "base" in pr else ""
        lines.append(f"• {pr['repo']} #{pr['number']}: {pr['title'][:100]} "
                     f"(by {pr['author']}){branches}\n  {pr['url']}")
    return title + "\n" + "\n".join(lines)
