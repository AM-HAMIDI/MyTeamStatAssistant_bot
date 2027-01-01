"""Builds and starts the application."""
import logging
import warnings
from logging.handlers import RotatingFileHandler

from telegram import LinkPreviewOptions
from telegram.error import TelegramError
from telegram.ext import Application, Defaults
from telegram.warnings import PTBUserWarning

from myteamstat import authorization
from myteamstat.agent.claude import watcher as claude_watcher
from myteamstat.config import Settings, load_settings
from myteamstat.database.claude import ClaudeStore
from myteamstat.database.github import NotificationStore
from myteamstat.github import watcher as github_watcher
from myteamstat.database.settings import SettingsStore
from myteamstat.handlers import basic, claude, github, pull_request, summary, theme
from myteamstat.paths import FROZEN, LOG_FILE

log = logging.getLogger(__name__)


async def publish_commands(app: Application) -> None:
    """Fill the Menu button next to the Telegram text box."""
    try:
        await app.bot.set_my_commands(basic.COMMANDS)
    except TelegramError as error:
        log.warning("Could not update the command menu: %r", error)


def build_app(settings: Settings) -> Application:
    defaults = Defaults(link_preview_options=LinkPreviewOptions(is_disabled=True))
    builder = Application.builder().token(settings.token).defaults(defaults)
    builder = builder.post_init(publish_commands)
    if settings.proxy_url:
        builder = builder.proxy(settings.proxy_url).get_updates_proxy(settings.proxy_url)
    with warnings.catch_warnings():
        if FROZEN:  # the library misreads file paths inside an executable
            warnings.filterwarnings("ignore", "`Application` instances", PTBUserWarning)
        app = builder.build()
    app.bot_data["settings"] = settings
    app.bot_data["store"] = NotificationStore(settings.db_path)
    app.bot_data["settings_store"] = SettingsStore(settings.db_path)
    app.bot_data["claude_store"] = ClaudeStore(settings.db_path)
    authorization.register(app, settings.owner_id)
    # Register new feature modules before basic, which holds the catch-all echo
    pull_request.register(app)  # first, because a comment may say anything
    github.register(app)
    claude.register(app)
    summary.register(app)
    theme.register(app)
    basic.register(app)
    github_watcher.register(app)
    claude_watcher.register(app)
    return app


def main(log_file: bool = False) -> None:
    handlers = None
    if log_file:
        handlers = [RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=1,
                                        encoding="utf-8")]
    logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", level=logging.INFO,
                        handlers=handlers)
    # httpx logs full request URLs, which contain your token
    logging.getLogger("httpx").setLevel(logging.WARNING)
    # The scheduler logs every run of every timer
    logging.getLogger("apscheduler").setLevel(logging.WARNING)
    try:
        build_app(load_settings()).run_polling()
    except SystemExit as error:
        if log_file and error.code:  # a service has no window to show it in
            log.error(error.code)
        raise
    except Exception:
        log.exception("The bot stopped")
        raise SystemExit(1) from None
