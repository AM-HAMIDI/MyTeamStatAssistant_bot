"""GitHub results: /github with everything, and /prs and /notifications."""
import asyncio

import httpx
from telegram.ext import Application

from myteamstat.github.invitation import fetch_invitations, format_invitations
from myteamstat.github.notification import fetch_unread, format_notifications
from myteamstat.github.pr import fetch_incoming, format_prs
from myteamstat.handlers.view import add_view

NO_TOKEN = "Add GITHUB_PAT to your .env file, then restart the bot."


async def _section(fetch, to_text, settings, **options) -> str:
    try:
        return to_text(await fetch(settings.github_token, settings.proxy_url, **options))
    except httpx.HTTPStatusError as error:
        return f"GitHub returned error {error.response.status_code}. Check your token."
    except httpx.HTTPError:
        return "Could not reach GitHub. Check your network or proxy."


async def _invitations(settings) -> str:
    try:
        items = await fetch_invitations(settings.github_token, settings.proxy_url)
    except httpx.HTTPStatusError as error:
        if error.response.status_code == 404:
            return "Invitations: your token needs the repo:invite scope."
        return f"Invitations: GitHub returned error {error.response.status_code}."
    except httpx.HTTPError:
        return "Invitations: could not reach GitHub."
    return format_invitations(items[:5]) if items else "No repository invitations."


async def everything(bot_data: dict) -> dict:
    settings = bot_data["settings"]
    if not settings.github_token:
        return {"text": NO_TOKEN}
    # Five of each keeps the message below Telegram's length limit
    return {"text": "\n\n".join(await asyncio.gather(
        _section(fetch_incoming, format_prs, settings, limit=5),
        _section(fetch_unread, format_notifications, settings, limit=5),
        _invitations(settings)))}


async def prs(bot_data: dict) -> dict:
    settings = bot_data["settings"]
    if not settings.github_token:
        return {"text": NO_TOKEN}
    return {"text": await _section(fetch_incoming, format_prs, settings, limit=10)}


async def notifications(bot_data: dict) -> dict:
    settings = bot_data["settings"]
    if not settings.github_token:
        return {"text": NO_TOKEN}
    return {"text": await _section(fetch_unread, format_notifications, settings, limit=10)}


def register(app: Application) -> None:
    add_view(app, "github", everything, main_button=True)
    add_view(app, "prs", prs)
    add_view(app, "notifications", notifications)
