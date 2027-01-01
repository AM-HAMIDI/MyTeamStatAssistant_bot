"""Claude buttons and the /claude and /tasks commands."""
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.error import BadRequest
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes

from myteamstat.agent.claude.messages import format_tasks, format_usage
from myteamstat.agent.claude.watcher import fail_dead_tasks

REFRESH = InlineKeyboardMarkup([[InlineKeyboardButton("Refresh", callback_data="tasks_refresh")]])


async def usage(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.callback_query:
        await update.callback_query.answer()
    await update.effective_message.reply_text(format_usage(context.bot_data["claude_store"].usage()))


def _table(context: ContextTypes.DEFAULT_TYPE) -> dict:
    store = context.bot_data["claude_store"]
    fail_dead_tasks(store)
    text = format_tasks(store.running(), store.recent(),
                        context.bot_data["settings"].claude_show_titles)
    return {"text": text, "parse_mode": ParseMode.HTML, "reply_markup": REFRESH}


async def tasks(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.callback_query:
        await update.callback_query.answer()
    await update.effective_message.reply_text(**_table(context))


async def refresh(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.callback_query.answer()
    try:
        await update.callback_query.edit_message_text(**_table(context))
    except BadRequest as error:
        if "not modified" not in str(error):
            raise


def register(app: Application) -> None:
    app.add_handler(CommandHandler("claude", usage))
    app.add_handler(CommandHandler("tasks", tasks))
    app.add_handler(CallbackQueryHandler(usage, pattern="^claude$"))
    app.add_handler(CallbackQueryHandler(tasks, pattern="^tasks$"))
    app.add_handler(CallbackQueryHandler(refresh, pattern="^tasks_refresh$"))
