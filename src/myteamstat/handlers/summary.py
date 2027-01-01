"""The Summary button, and the summary that is sent once a day."""
import logging

from telegram.error import TelegramError
from telegram.ext import Application, ContextTypes
from tzlocal import get_localzone

from myteamstat.agent.claude.watcher import fail_dead_tasks
from myteamstat.handlers.view import add_view, github_of, picture
from myteamstat.summary import build_summary, format_summary
from myteamstat.themes import current_theme

RETRY_SECONDS = 300
log = logging.getLogger(__name__)


async def render(bot_data: dict) -> dict:
    store = bot_data["claude_store"]
    fail_dead_tasks(store)
    github = github_of(bot_data) if bot_data["settings"].github_token else None
    summary, theme = await build_summary(store, github), current_theme(bot_data)
    return await picture("summary", "draw_summary", summary, theme) \
        or {"text": format_summary(summary, theme.icons)}


async def send_daily(context: ContextTypes.DEFAULT_TYPE) -> None:
    content, owner = await render(context.bot_data), context.bot_data["settings"].owner_id
    try:
        if "photo" in content:
            await context.bot.send_photo(owner, **content)
        else:
            await context.bot.send_message(owner, **content)
    except TelegramError as error:
        log.warning("Daily summary failed, trying again later: %r", error)
        context.job_queue.run_once(send_daily, RETRY_SECONDS)


def register(app: Application) -> None:
    add_view(app, "summary", render, main_button=True)
    settings = app.bot_data["settings"]
    if settings.summary_time and settings.owner_id:
        # No grace limit: after a sleep, the summary is sent when the device wakes up
        app.job_queue.run_daily(send_daily, settings.summary_time.replace(tzinfo=get_localzone()),
                                job_kwargs={"misfire_grace_time": None})
