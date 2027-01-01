"""Checks GitHub on a timer and sends new alerts to the owner."""
import logging
from datetime import datetime

import httpx
from telegram import InlineKeyboardMarkup
from telegram.ext import Application, ContextTypes

from myteamstat.github.invitation import fetch_invitations, format_invitations
from myteamstat.github.notification import fetch_unread, format_notifications
from myteamstat.github.pr import (
    add_branches,
    api_url,
    fetch_incoming,
    fetch_mine,
    fetch_refused,
    format_prs,
    login,
)
from myteamstat.github.refusal import closed_without_merge, requested_changes
from myteamstat.handlers.pull_request import pr_buttons
from myteamstat.handlers.view import github_of
from myteamstat.themes import current_theme

log = logging.getLogger(__name__)

BATCH = 10
# A notification this soon after a pull request opens is about the opening itself
SAME_EVENT_SECONDS = 120


async def _send_new(context, items: list[dict], to_text, buttons: bool = False) -> None:
    store = context.bot_data["store"]
    new = store.unseen(items)
    for start in range(0, len(new), BATCH):
        batch = new[start:start + BATCH]
        markup = InlineKeyboardMarkup(pr_buttons(store, batch)) if buttons else None
        await context.bot.send_message(context.bot_data["settings"].owner_id, await to_text(batch),
                                       reply_markup=markup)
        # Saved only after sending, so a failed message is retried next time
        store.mark_sent(batch)
    store.mark_sent(items)


async def check_prs(context) -> list[dict]:
    github = github_of(context.bot_data)

    def text_with(title: str):
        async def to_text(batch):
            return format_prs([await add_branches(pr, github) for pr in batch], title)
        return to_text

    incoming = await fetch_incoming(github)
    await _send_new(context, incoming, text_with("New pull requests:"), buttons=True)
    mine = await fetch_mine(github)
    await _send_new(context, mine, text_with("Your pull request is open. Press it to check, "
                                             "comment or merge:"), buttons=True)
    return incoming + mine


async def check_refused(context) -> None:
    """Your own pull requests that were not accepted."""
    store, github = context.bot_data["store"], github_of(context.bot_data)
    icon = current_theme(context.bot_data).icons["failed"]
    changes, closed = await fetch_refused(github)
    for prs, kind in ((changes, "changes"), (closed, "closed")):
        # Details are only read again after something happened in the pull request
        looked_at = {pr["url"]: {"id": f"{kind}-seen:{pr['url']}", "updated_at": pr["changed_at"]}
                     for pr in prs}
        for pr in prs:
            mark = looked_at[pr["url"]]
            if store.unseen([mark]):
                alerts = await requested_changes(pr, github) if kind == "changes" \
                    else await closed_without_merge(pr, await login(github), github)
                for alert in store.unseen(alerts):
                    await context.bot.send_message(
                        context.bot_data["settings"].owner_id, f"{icon} {alert['text']}",
                        reply_markup=InlineKeyboardMarkup(pr_buttons(store, [pr])))
                    store.mark_sent([alert])
                store.mark_sent(alerts)
            store.mark_sent([mark])


async def check_invitations(context) -> None:
    if context.bot_data.get("invitations_off"):
        return
    try:
        items = await fetch_invitations(github_of(context.bot_data))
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
    opened = {api_url(pr): pr["updated_at"] for pr in prs}
    items = await fetch_unread(github_of(context.bot_data), limit=50)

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
        await check_refused(context)
    except httpx.HTTPError as error:
        log.warning("Check of your own pull requests failed: %r", error)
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
