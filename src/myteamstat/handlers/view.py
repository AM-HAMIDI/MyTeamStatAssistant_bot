"""Shows a result as a message with a Refresh button that updates it in place."""
import asyncio
import logging
from collections.abc import Awaitable, Callable
from importlib import import_module

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto, Update
from telegram.constants import ChatAction
from telegram.error import BadRequest
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from myteamstat.github.client import GitHub
from myteamstat.handlers.basic import button

Render = Callable[[dict], Awaitable[dict]]
log = logging.getLogger(__name__)


def github_of(bot_data: dict) -> GitHub:
    settings = bot_data["settings"]
    return GitHub(settings.github_token or "", settings.proxy_url)


async def picture(module: str, function: str, *arguments) -> dict | None:
    """Draw an image, or return None on a device without Pillow."""
    try:
        draw = getattr(import_module(f"myteamstat.images.{module}"), function)
    except ImportError as error:
        log.warning("Images are off, text is used instead: %s", error)
        return None
    # In a thread, so the bot can answer other messages meanwhile
    return {"photo": await asyncio.to_thread(draw, *arguments)}


async def send(message, content: dict, markup) -> None:
    reply = message.reply_photo if "photo" in content else message.reply_text
    await reply(**content, reply_markup=markup)


async def replace(query, content: dict, markup) -> None:
    """Change a message in place."""
    try:
        if "photo" in content:
            await query.edit_message_media(InputMediaPhoto(content["photo"]), reply_markup=markup)
        elif query.message.photo:  # Telegram cannot turn a picture into text
            await send(query.message, content, markup)
        else:
            await query.edit_message_text(**content, reply_markup=markup)
    except BadRequest as error:
        if "not modified" not in str(error):
            raise


def add_view(app: Application, name: str, render: Render, main_button: bool = False) -> None:
    """Answer /name, its button and its Refresh.

    `render` turns bot_data into a message, with optional `buttons` above Refresh.
    """
    refresh_key = InlineKeyboardButton("🔄 Refresh", callback_data=f"refresh:{name}")

    async def result(context: ContextTypes.DEFAULT_TYPE) -> tuple[dict, InlineKeyboardMarkup]:
        content = await render(context.bot_data)
        return content, InlineKeyboardMarkup([*content.pop("buttons", []), [refresh_key]])

    async def show(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        await update.effective_chat.send_action(ChatAction.TYPING)
        await send(update.message, *await result(context))

    async def refresh(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        await update.callback_query.answer("Updating…")
        await replace(update.callback_query, *await result(context))

    app.add_handler(CommandHandler(name, show, filters.UpdateType.MESSAGE))
    app.add_handler(CallbackQueryHandler(refresh, pattern=f"^refresh:{name}$"))
    if main_button:
        app.add_handler(MessageHandler(button(name), show))
