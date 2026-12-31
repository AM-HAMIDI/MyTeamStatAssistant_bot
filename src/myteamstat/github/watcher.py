"""Checks GitHub on a timer and sends new notifications to the owner."""
import logging

import httpx
from telegram.ext import Application, ContextTypes

from myteamstat.github.notification import fetch_unread, format_notifications

log = logging.getLogger(__name__)


async def check_github(context: ContextTypes.DEFAULT_TYPE) -> None:
    settings = context.bot_data["settings"]
    store = context.bot_data["store"]
    try:
        items = await fetch_unread(settings.github_token, settings.proxy_url, limit=50)
    except httpx.HTTPError as error:
        log.warning("GitHub check failed: %r", error)
        return
    new = store.unseen(items)
    for start in range(0, len(new), 10):
        batch = new[start:start + 10]
        await context.bot.send_message(
            settings.owner_id, format_notifications(batch, "New GitHub notifications:"))
        # Saved only after sending, so a failed message is retried next time
        store.mark_sent(batch)


def register(app: Application) -> None:
    settings = app.bot_data["settings"]
    if not (settings.github_token and settings.owner_id):
        log.warning("GitHub alerts are off: set GITHUB_PAT and OWNER_ID")
        return
    app.job_queue.run_repeating(check_github, interval=settings.poll_minutes * 60, first=10)