"""Builds and starts the application."""
import logging

from telegram.ext import Application

from myteamstat import authorization
from myteamstat.config import Settings, load_settings
from myteamstat.database.database import NotificationStore
from myteamstat.github import watcher
from myteamstat.handlers import basic, github


def build_app(settings: Settings) -> Application:
    builder = Application.builder().token(settings.token)
    if settings.proxy_url:
        builder = builder.proxy(settings.proxy_url).get_updates_proxy(settings.proxy_url)
    app = builder.build()
    app.bot_data["settings"] = settings
    app.bot_data["store"] = NotificationStore(settings.db_path)
    authorization.register(app, settings.owner_id)
    # Register new feature modules before basic, which holds the catch-all echo
    github.register(app)
    basic.register(app)
    watcher.register(app)
    return app


def main() -> None:
    logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", level=logging.INFO)
    # httpx logs full request URLs, which contain your token
    logging.getLogger("httpx").setLevel(logging.WARNING)
    build_app(load_settings()).run_polling()