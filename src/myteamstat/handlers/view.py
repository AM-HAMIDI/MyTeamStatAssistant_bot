"""Shows a result as a message with a Refresh button that updates it in place."""
from collections.abc import Awaitable, Callable

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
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

from myteamstat.handlers.basic import button

Render = Callable[[dict], Awaitable[dict]]


def add_view(app: Application, name: str, render: Render, main_button: bool = False) -> None:
    """Answer /name, its button and its Refresh. `render` turns bot_data into a message."""
    markup = InlineKeyboardMarkup([[
        InlineKeyboardButton("🔄 Refresh", callback_data=f"refresh:{name}")]])

    async def show(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        await update.effective_chat.send_action(ChatAction.TYPING)
        await update.message.reply_text(**await render(context.bot_data), reply_markup=markup)

    async def refresh(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        query = update.callback_query
        await query.answer("Updating…")
        try:
            await query.edit_message_text(**await render(context.bot_data), reply_markup=markup)
        except BadRequest as error:
            if "not modified" not in str(error):
                raise

    app.add_handler(CommandHandler(name, show, filters.UpdateType.MESSAGE))
    app.add_handler(CallbackQueryHandler(refresh, pattern=f"^refresh:{name}$"))
    if main_button:
        app.add_handler(MessageHandler(button(name), show))
