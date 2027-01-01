"""GitHub results: /github with everything, and /prs and /notifications."""
import asyncio

import httpx
from telegram.ext import Application

from myteamstat.github.client import problem
from myteamstat.github.invitation import fetch_invitations, format_invitations
from myteamstat.github.notification import fetch_unread, format_notifications
from myteamstat.github.pr import fetch_incoming, fetch_mine, format_prs
from myteamstat.handlers.pull_request import pr_buttons
from myteamstat.handlers.view import add_view, github_of

NO_TOKEN = "Add GITHUB_PAT to your .env file, then restart the bot."


def _format_mine(prs: list[dict]) -> str:
    return format_prs(prs, "Your open pull requests:", "You have no open pull requests.")


async def _section(request, to_text) -> tuple[str, list]:
    """The text, and the items behind it."""
    try:
        items = await request
    except httpx.HTTPError as error:
        return problem(error), []
    return to_text(items), items


async def _invitations(github) -> tuple[str, list]:
    try:
        items = await fetch_invitations(github)
    except httpx.HTTPStatusError as error:
        if error.response.status_code == 404:
            return "Invitations: your token needs the repo:invite scope.", []
        return f"Invitations: {problem(error)}", []
    except httpx.HTTPError as error:
        return f"Invitations: {problem(error)}", []
    return format_invitations(items[:5]) if items else "No repository invitations.", []


async def everything(bot_data: dict) -> dict:
    if not bot_data["settings"].github_token:
        return {"text": NO_TOKEN}
    github = github_of(bot_data)
    # Few of each keeps the message below Telegram's length limit
    incoming, unread, invitations = await asyncio.gather(
        _section(fetch_incoming(github, limit=5), format_prs),
        _section(fetch_unread(github, limit=5), format_notifications),
        _invitations(github))
    return {"text": "\n\n".join([incoming[0], unread[0], invitations[0]]),
            "buttons": pr_buttons(bot_data["store"], incoming[1])}


async def prs(bot_data: dict) -> dict:
    if not bot_data["settings"].github_token:
        return {"text": NO_TOKEN}
    github = github_of(bot_data)
    incoming, mine = await asyncio.gather(
        _section(fetch_incoming(github, limit=6), format_prs),
        _section(fetch_mine(github, limit=6), _format_mine))
    return {"text": f"{incoming[0]}\n\n{mine[0]}",
            "buttons": pr_buttons(bot_data["store"], incoming[1] + mine[1])}


async def notifications(bot_data: dict) -> dict:
    if not bot_data["settings"].github_token:
        return {"text": NO_TOKEN}
    text, _ = await _section(fetch_unread(github_of(bot_data), limit=10), format_notifications)
    return {"text": text}


def register(app: Application) -> None:
    add_view(app, "github", everything, main_button=True)
    add_view(app, "prs", prs)
    add_view(app, "notifications", notifications)
