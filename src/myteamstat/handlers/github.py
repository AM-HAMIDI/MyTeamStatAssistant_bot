"""The GitHub button and the /notifications command."""
import httpx
from telegram import Update
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes

from myteamstat.github.notification import fetch_unread, format_notifications


async def notifications(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.callback_query:
        await update.callback_query.answer()
    settings = context.bot_data["settings"]
    if not settings.github_token:
        text = "Add GITHUB_PAT to your .env file, then restart the bot."
    else:
        try:
            items = await fetch_unread(settings.github_token, settings.proxy_url)
            text = format_notifications(items)
        except httpx.HTTPStatusError as error:
            text = f"GitHub returned error {error.response.status_code}. Check your token."
        except httpx.RequestError:
            text = "Could not reach GitHub. Check your network or proxy."
    await update.effective_message.reply_text(text)


def register(app: Application) -> None:
    app.add_handler(CommandHandler("notifications", notifications))
    app.add_handler(CallbackQueryHandler(notifications, pattern="^github$"))
