"""Checks GitHub on a timer and sends new alerts to the owner."""
import logging
from datetime import datetime

import httpx
from telegram.ext import Application, ContextTypes

from myteamstat.github.invitation import fetch_invitations, format_invitations
from myteamstat.github.notification import fetch_unread, format_notifications
from myteamstat.github.pr import add_branches, api_url, fetch_incoming, format_prs

log = logging.getLogger(__name__)

BATCH = 10
# A notification this soon after a pull request opens is about the opening itself
SAME_EVENT_SECONDS = 120


async def _send_new(context, items: list[dict], to_text) -> None:
    store = context.bot_data["store"]
    new = store.unseen(items)
    for start in range(0, len(new), BATCH):
        batch = new[start:start + BATCH]
        await context.bot.send_message(context.bot_data["settings"].owner_id, await to_text(batch))
        # Saved only after sending, so a failed message is retried next time
        store.mark_sent(batch)
    store.mark_sent(items)


async def check_prs(context) -> list[dict]:
    settings = context.bot_data["settings"]
    access = (settings.github_token, settings.proxy_url)

    async def to_text(batch):
        return format_prs([await add_branches(pr, *access) for pr in batch], "New pull requests:")

    prs = await fetch_incoming(*access)
    await _send_new(context, prs, to_text)
    return prs


async def check_invitations(context) -> None:
    settings = context.bot_data["settings"]
    if context.bot_data.get("invitations_off"):
        return
    try:
        items = await fetch_invitations(settings.github_token, settings.proxy_url)
    except httpx.HTTPStatusError as error:
        if error.response.status_code != 404:
            raise
        context.bot_data["invitations_off"] = True
        log.warning("Invitation alerts are off: GITHUB_PAT needs the repo:invite scope")
        return

    async def to_text(batch):
        return format_invitations(batch)

    await _send_new(context, items, to_text)


def announces_pr(item: dict, opened: dict[str, str]) -> bool:
    """True when a notification only repeats a pull request alert."""
    created = opened.get(item["subject"].get("url"))
    if not created:
        return False
    delay = datetime.fromisoformat(item["updated_at"].replace("Z", "+00:00")) \
        - datetime.fromisoformat(created.replace("Z", "+00:00"))
    return delay.total_seconds() < SAME_EVENT_SECONDS


async def check_notifications(context, prs: list[dict]) -> None:
    settings = context.bot_data["settings"]
    opened = {api_url(pr): pr["updated_at"] for pr in prs}
    items = await fetch_unread(settings.github_token, settings.proxy_url, limit=50)

    async def to_text(batch):
        return format_notifications(batch, "New GitHub notifications:")

    # Remembered as sent, or they would appear once the pull request closes
    context.bot_data["store"].mark_sent([i for i in items if announces_pr(i, opened)])
    await _send_new(context, items, to_text)


async def check_github(context: ContextTypes.DEFAULT_TYPE) -> None:
    context.bot_data["store"].clean()
    prs: list[dict] = []
    # Each check stands alone, so one failing does not stop the others
    try:
        prs = await check_prs(context)
    except httpx.HTTPError as error:
        log.warning("Pull request check failed: %r", error)
    try:
        await check_invitations(context)
    except httpx.HTTPError as error:
        log.warning("Invitation check failed: %r", error)
    try:
        await check_notifications(context, prs)
    except httpx.HTTPError as error:
        log.warning("Notification check failed: %r", error)


def register(app: Application) -> None:
    settings = app.bot_data["settings"]
    if not (settings.github_token and settings.owner_id):
        log.warning("GitHub alerts are off: set GITHUB_PAT and OWNER_ID")
        return
    app.job_queue.run_repeating(check_github, interval=settings.poll_minutes * 60, first=10)
