"""The Theme button: shows a preview and applies a theme with one press."""
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from myteamstat.agent.claude.example import example_board
from myteamstat.handlers.basic import button, main_buttons
from myteamstat.handlers.view import picture, replace, send
from myteamstat.themes import Theme, all_themes, current_theme


async def _preview(theme: Theme) -> dict:
    return await picture("task_table", "draw_task_table", example_board(), theme) \
        or {"text": f"Theme: {theme.title}"}


def _choices(current: Theme) -> InlineKeyboardMarkup:
    # Telegram limits callback data to 64 bytes
    keys = [InlineKeyboardButton(f"{'✓ ' if name == current.name else ''}{theme.title}",
                                 callback_data=f"theme:{name}",
                                 style="success" if name == current.name else None)
            for name, theme in all_themes().items() if len(name.encode()) <= 50]
    return InlineKeyboardMarkup([keys[start:start + 3] for start in range(0, len(keys), 3)])


async def choose(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    theme = current_theme(context.bot_data)
    await send(update.message, await _preview(theme), _choices(theme))


async def apply(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    name = query.data.partition(":")[2]
    if name == current_theme(context.bot_data).name or name not in all_themes():
        await query.answer()
        return
    context.bot_data["settings_store"].set("theme", name)
    theme = current_theme(context.bot_data)
    await query.answer(theme.title)
    await replace(query, await _preview(theme), _choices(theme))
    # Main buttons can only change together with a new message
    await query.message.reply_text(f"Theme changed to {theme.title}.",
                                   reply_markup=main_buttons(theme))


def register(app: Application) -> None:
    app.add_handler(CommandHandler("theme", choose, filters.UpdateType.MESSAGE))
    app.add_handler(MessageHandler(button("theme"), choose))
    app.add_handler(CallbackQueryHandler(apply, pattern="^theme:"))
