"""Builds and starts the application."""
import logging

from telegram import LinkPreviewOptions
from telegram.ext import Application, Defaults

from myteamstat import authorization
from myteamstat.agent.claude import watcher as claude_watcher
from myteamstat.config import Settings, load_settings
from myteamstat.database.claude import ClaudeStore
from myteamstat.database.github import NotificationStore
from myteamstat.github import watcher as github_watcher
from myteamstat.handlers import basic, claude, github


def build_app(settings: Settings) -> Application:
    defaults = Defaults(link_preview_options=LinkPreviewOptions(is_disabled=True))
    builder = Application.builder().token(settings.token).defaults(defaults)
    if settings.proxy_url:
        builder = builder.proxy(settings.proxy_url).get_updates_proxy(settings.proxy_url)
    app = builder.build()
    app.bot_data["settings"] = settings
    app.bot_data["store"] = NotificationStore(settings.db_path)
    app.bot_data["claude_store"] = ClaudeStore(settings.db_path)
    authorization.register(app, settings.owner_id)
    # Register new feature modules before basic, which holds the catch-all echo
    github.register(app)
    claude.register(app)
    basic.register(app)
    github_watcher.register(app)
    claude_watcher.register(app)
    return app


def main() -> None:
    logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", level=logging.INFO)
    # httpx logs full request URLs, which contain your token
    logging.getLogger("httpx").setLevel(logging.WARNING)
    # The scheduler logs every run of every timer
    logging.getLogger("apscheduler").setLevel(logging.WARNING)
    build_app(load_settings()).run_polling()
