"""GitHub buttons and the /notifications and /prs commands."""
import httpx
from telegram import Update
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes

from myteamstat.github.notification import fetch_unread, format_notifications
from myteamstat.github.pr import fetch_incoming, format_prs


async def _reply(update: Update, context: ContextTypes.DEFAULT_TYPE, fetch, to_text) -> None:
    if update.callback_query:
        await update.callback_query.answer()
    settings = context.bot_data["settings"]
    if not settings.github_token:
        text = "Add GITHUB_PAT to your .env file, then restart the bot."
    else:
        try:
            text = to_text(await fetch(settings.github_token, settings.proxy_url, limit=10))
        except httpx.HTTPStatusError as error:
            text = f"GitHub returned error {error.response.status_code}. Check your token."
        except httpx.RequestError:
            text = "Could not reach GitHub. Check your network or proxy."
    await update.effective_message.reply_text(text)


async def notifications(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _reply(update, context, fetch_unread, format_notifications)


async def prs(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _reply(update, context, fetch_incoming, format_prs)


def register(app: Application) -> None:
    app.add_handler(CommandHandler("notifications", notifications))
    app.add_handler(CommandHandler("prs", prs))
    app.add_handler(CallbackQueryHandler(notifications, pattern="^github$"))
    app.add_handler(CallbackQueryHandler(prs, pattern="^prs$"))
