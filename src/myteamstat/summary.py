"""Collects one day of work: Claude tasks, Claude usage and GitHub."""
import asyncio
import time
from dataclasses import dataclass
from datetime import datetime

import httpx

from myteamstat.agent.claude.board import duration, today
from myteamstat.agent.claude.messages import WINDOW_NAMES
from myteamstat.github.client import GitHub
from myteamstat.github.notification import fetch_unread
from myteamstat.github.pr import fetch_incoming, fetch_mine, fetch_refused

MAX_PROJECTS = 6
GITHUB_LABELS = {"incoming": "Pull requests waiting for you", "mine": "Your open pull requests",
                 "refused": "Yours with requested changes", "unread": "Unread notifications"}
LIMIT = 50  # larger numbers are shown as 50+


@dataclass(frozen=True)
class Project:
    name: str
    tasks: int
    seconds: int


@dataclass(frozen=True)
class Summary:
    day: str
    done: int
    failed: int
    seconds: int
    projects: list[Project]  # longest first
    usage: list[tuple[str, float, str]]  # limit, percent used, when it resets
    github: dict[str, str]  # empty without a token


async def _count(request) -> str:
    try:
        items = await request
    except httpx.HTTPError:
        return "?"
    return f"{LIMIT}+" if len(items) >= LIMIT else str(len(items))


async def _refused(github: GitHub) -> list:
    return (await fetch_refused(github))[0]


async def build_summary(store, github: GitHub | None) -> Summary:
    projects = [Project(row["project"], row["tasks"], row["seconds"])
                for row in store.projects_since(today())]
    usage = [(WINDOW_NAMES.get(row["window"], row["window"]), row["used"],
              f"resets in {duration(row['resets_at'] - time.time())}")
             for row in store.usage() if row["resets_at"] > time.time()]
    counts = {}
    if github:
        counts = dict(zip(GITHUB_LABELS, await asyncio.gather(
            _count(fetch_incoming(github, LIMIT)), _count(fetch_mine(github, LIMIT)),
            _count(_refused(github)), _count(fetch_unread(github, LIMIT)))))
    return Summary(
        day=datetime.fromtimestamp(time.time()).strftime("%A, %d %B"),
        done=store.count_since("done", today()), failed=store.count_since("failed", today()),
        seconds=sum(project.seconds for project in projects),
        projects=projects, usage=usage, github=counts)


def format_summary(summary: Summary, icons: dict) -> str:
    """The summary as text, for devices that cannot draw the image."""
    lines = [f"Daily summary: {summary.day}", "",
             f"{icons['done']} {summary.done} tasks done",
             f"{icons['failed']} {summary.failed} tasks failed",
             f"Claude worked for {duration(summary.seconds)}"]
    lines += [f"• {project.name[:60]}: {duration(project.seconds)}, tasks: {project.tasks}"
              for project in summary.projects[:MAX_PROJECTS]]
    if summary.usage:
        lines += ["", "Claude usage"]
        lines += [f"• {name}: {used:.0f}%, {resets}" for name, used, resets in summary.usage]
    if summary.github:
        lines += ["", "GitHub"]
        lines += [f"• {GITHUB_LABELS[key]}: {value}" for key, value in summary.github.items()]
    return "\n".join(lines)
