"""One pull request in detail, and what you can do with it: comment, approve, merge."""
import asyncio
from dataclasses import dataclass, field
from html import escape

import httpx

from myteamstat.github.client import GitHub

# GitHub works out whether a merge is possible only after someone asks
MERGE_CHECK_TRIES = 4
MERGE_CHECK_SECONDS = 1.5
BAD = ("failure", "timed_out", "cancelled", "action_required", "startup_failure", "error")


@dataclass
class PullRequest:
    repo: str
    number: int
    title: str
    author: str
    url: str
    head: str
    base: str
    sha: str
    state: str  # open, draft, closed or merged
    size: str
    conflict: bool
    merge_problem: str  # empty when merging is possible
    merge_method: str
    mine: bool
    approved_by: list[str] = field(default_factory=list)
    refused_by: list[str] = field(default_factory=list)
    checks_passed: int = 0
    checks_running: int = 0
    checks_failed: list[str] = field(default_factory=list)
    shared_files: list[str] = field(default_factory=list)

    @property
    def name(self) -> str:
        return f"{self.repo} #{self.number}"


def _count(number: int, word: str) -> str:
    return f"{number} {word}" if number == 1 else f"{number} {word}s"


async def _optional(request, default):
    """Details that are nice to have must not hide the pull request."""
    try:
        return await request
    except httpx.HTTPError:
        return default


def _merge_problem(data: dict, repo: dict) -> str:
    state = data.get("mergeable_state")
    if data["state"] != "open":
        return "It is already merged." if data["merged"] else "It is closed."
    if data["draft"]:
        return "It is still a draft."
    if data["mergeable"] is False or state == "dirty":
        return "It has a merge conflict."
    if data["mergeable"] is None:
        return "GitHub is still checking for conflicts. Press Refresh in a moment."
    if not repo.get("permissions", {}).get("push"):
        return "You cannot merge in this repository."
    if state == "blocked":
        return "The rules of this branch block it, for example a missing review or check."
    if state == "behind":
        return f"The branch must first be updated from {data['base']['ref']}."
    return ""


async def fetch(repo: str, number: int, github: GitHub) -> PullRequest:
    path = f"/repos/{repo}"
    data = await github.get(f"{path}/pulls/{number}")
    for _ in range(MERGE_CHECK_TRIES - 1):
        if data["state"] != "open" or data["mergeable"] is not None:
            break
        await asyncio.sleep(MERGE_CHECK_SECONDS)
        data = await github.get(f"{path}/pulls/{number}")
    sha = data["head"]["sha"]
    settings, me, reviews, runs, statuses = await asyncio.gather(
        github.get(path),
        github.get("/user"),
        _optional(github.get(f"{path}/pulls/{number}/reviews", per_page=100), []),
        _optional(github.get(f"{path}/commits/{sha}/check-runs", per_page=100), {"check_runs": []}),
        _optional(github.get(f"{path}/commits/{sha}/status", per_page=100), {"statuses": []}))

    methods = [method for method, setting in (
        ("merge", "allow_merge_commit"), ("squash", "allow_squash_merge"),
        ("rebase", "allow_rebase_merge")) if settings.get(setting, method == "merge")]
    author = (data["user"] or {}).get("login", "ghost")
    pr = PullRequest(
        repo=repo, number=number, title=data["title"], author=author, url=data["html_url"],
        head=data["head"]["label"] or data["head"]["ref"], base=data["base"]["ref"], sha=sha,
        state="merged" if data["merged"] else "draft" if data["draft"] and data["state"] == "open"
        else data["state"],
        size=f"{_count(data['commits'], 'commit')}, {_count(data['changed_files'], 'file')}, "
             f"+{data['additions']} −{data['deletions']}",
        conflict=data["state"] == "open" and (
            data["mergeable"] is False or data.get("mergeable_state") == "dirty"),
        merge_problem=_merge_problem(data, settings),
        merge_method=methods[0] if methods else "merge",
        mine=author == me["login"])

    latest = {}
    for review in reviews:
        if review["state"] in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
            latest[(review["user"] or {}).get("login", "ghost")] = review["state"]
    pr.approved_by = [user for user, state in latest.items() if state == "APPROVED"]
    pr.refused_by = [user for user, state in latest.items() if state == "CHANGES_REQUESTED"]

    results = [(run["name"], run["conclusion"]) for run in runs["check_runs"]]
    results += [(status["context"], None if status["state"] == "pending" else status["state"])
                for status in statuses["statuses"]]
    pr.checks_failed = [name for name, result in results if result in BAD]
    pr.checks_running = sum(result is None for _, result in results)
    pr.checks_passed = len(results) - len(pr.checks_failed) - pr.checks_running

    if pr.conflict:
        ours, theirs = await asyncio.gather(
            _optional(github.get(f"{path}/pulls/{number}/files", per_page=100), []),
            _optional(github.get(f"{path}/compare/{sha}...{pr.base}"), {}))
        names = {file["filename"] for file in theirs.get("files") or []}
        pr.shared_files = [file["filename"] for file in ours if file["filename"] in names]
    return pr


def describe(pr: PullRequest) -> str:
    """HTML for Telegram."""
    def names(items: list[str]) -> str:
        extra = f" and {len(items) - 5} more" if len(items) > 5 else ""
        return escape(", ".join(items[:5])) + extra

    lines = [f"<b>{escape(pr.name)}</b> ({pr.state})", escape(pr.title[:200]), "",
             f"By {escape(pr.author)}: {escape(pr.head)} → {escape(pr.base)}", pr.size]
    if pr.approved_by:
        lines.append(f"✅ Approved by {names(pr.approved_by)}")
    if pr.refused_by:
        lines.append(f"❌ Changes requested by {names(pr.refused_by)}")
    if not pr.approved_by and not pr.refused_by:
        lines.append("No reviews yet")
    if pr.checks_failed:
        lines.append(f"❌ Failed checks: {names(pr.checks_failed)}")
    if pr.checks_running:
        lines.append(f"⏳ {_count(pr.checks_running, 'check')} still running")
    if pr.checks_passed and not pr.checks_failed and not pr.checks_running:
        lines.append(f"✅ Checks passed: {pr.checks_passed}")
    if pr.conflict:
        lines += ["", "⚠️ <b>Merge conflict</b>",
                  "Both branches changed the same code. Solve this in your code editor, where you "
                  "can read and test the result. It cannot be done safely from here."]
        if pr.shared_files:
            shown = "\n".join(f"• {escape(name[:100])}" for name in pr.shared_files[:10])
            more = f"\n• and {len(pr.shared_files) - 10} more" if len(pr.shared_files) > 10 else ""
            lines += ["", f"Files changed on both sides:\n{shown}{more}"]
        lines += ["", f"<pre>gh pr checkout {pr.number}\ngit fetch origin\n"
                      f"git merge origin/{escape(pr.base)}\n"
                      "# solve the conflicts and test, then:\ngit commit\ngit push</pre>"]
    elif pr.state == "open":
        lines += ["", escape(f"Cannot be merged now. {pr.merge_problem}") if pr.merge_problem
                  else "Ready to merge."]
    return "\n".join(lines)


async def comment(repo: str, number: int, text: str, github: GitHub) -> str:
    """Post a comment and return its address."""
    data = await github.send("POST", f"/repos/{repo}/issues/{number}/comments", {"body": text})
    return data["html_url"]


async def approve(pr: PullRequest, github: GitHub) -> None:
    # The commit is named, so code pushed meanwhile is not approved by accident
    await github.send("POST", f"/repos/{pr.repo}/pulls/{pr.number}/reviews",
                      {"event": "APPROVE", "commit_id": pr.sha})


async def merge(pr: PullRequest, github: GitHub) -> None:
    # GitHub refuses when the branch no longer ends at this commit
    await github.send("PUT", f"/repos/{pr.repo}/pulls/{pr.number}/merge",
                      {"sha": pr.sha, "merge_method": pr.merge_method})
