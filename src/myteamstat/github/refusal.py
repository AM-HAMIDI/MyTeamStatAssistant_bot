"""Explains why one of your pull requests was not accepted."""
import asyncio

from myteamstat.github.client import GitHub

MAX_COMMENTS = 5


def _short(text: str | None, length: int) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= length else text[:length - 1] + "…"


async def requested_changes(pr: dict, github: GitHub) -> list[dict]:
    """One alert for each review that asks for changes."""
    path = f"/repos/{pr['repo']}/pulls/{pr['number']}/reviews"
    reviews = [review for review in await github.get(path, per_page=100)
               if review["state"] == "CHANGES_REQUESTED"]
    comments = await asyncio.gather(*(
        github.get(f"{path}/{review['id']}/comments", per_page=MAX_COMMENTS) for review in reviews))
    alerts = []
    for review, notes in zip(reviews, comments):
        lines = [f"{(review['user'] or {}).get('login', 'Someone')} requested changes on your "
                 f"pull request {pr['repo']} #{pr['number']}: {pr['title'][:100]}"]
        if review["body"]:
            lines.append(f"\n“{_short(review['body'], 600)}”")
        for note in notes:
            line = note.get("line") or note.get("original_line")
            place = f"{note['path']}:{line}" if line else note["path"]
            lines.append(f"\n• {place}\n  {_short(note['body'], 250)}")
        alerts.append({"id": f"review:{review['id']}", "updated_at": review["submitted_at"],
                       "pr": pr, "text": "\n".join(lines)})
    return alerts


async def closed_without_merge(pr: dict, me: str, github: GitHub) -> list[dict]:
    """One alert, unless you closed it yourself."""
    issue = await github.get(f"/repos/{pr['repo']}/issues/{pr['number']}")
    closer = (issue.get("closed_by") or {}).get("login", "someone")
    if closer == me:
        return []
    text = (f"Your pull request {pr['repo']} #{pr['number']} was closed without a merge "
            f"by {closer}: {pr['title'][:100]}")
    if issue["comments"]:
        # Comments come oldest first, 100 per page
        notes = await github.get(f"/repos/{pr['repo']}/issues/{pr['number']}/comments",
                                 per_page=100, page=(issue["comments"] - 1) // 100 + 1)
        others = [note for note in notes if (note["user"] or {}).get("login") != me]
        if others:
            author = (others[-1]["user"] or {}).get("login", "Someone")
            text += f"\n\nLast comment, from {author}:\n“{_short(others[-1]['body'], 600)}”"
    return [{"id": f"closed:{pr['url']}", "updated_at": issue["closed_at"], "pr": pr, "text": text}]
