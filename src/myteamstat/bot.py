"""Builds and starts the application."""
import logging

from telegram.ext import Application

from myteamstat.config import load_settings
from myteamstat.handlers import basic


def build_app(token: str, proxy_url: str | None = None) -> Application:
    builder = Application.builder().token(token)
    if proxy_url:
        builder = builder.proxy(proxy_url).get_updates_proxy(proxy_url)
    app = builder.build()
    # Register new feature modules before basic, which holds the catch-all echo
    basic.register(app)
    return app


def main() -> None:
    logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", level=logging.INFO)
    # httpx logs full request URLs, which contain your token
    logging.getLogger("httpx").setLevel(logging.WARNING)
    settings = load_settings()
    build_app(settings.token, settings.proxy_url).run_polling()
