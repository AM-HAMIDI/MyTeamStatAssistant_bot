"""Basic commands: start, help, add, buttons and echo."""
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

HELP_TEXT = (
    "/start - show the menu\n"
    "/help - list commands\n"
    "/add 2 3 - add numbers\n"
    "/notifications - unread GitHub notifications\n"
    "/prs - open pull requests to your repositories\n"
    "/tasks - table of Claude tasks\n"
    "/claude - Claude usage and reset times\n"
    "Send any text and I will repeat it."
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    keyboard = InlineKeyboardMarkup([[
        InlineKeyboardButton("Notifications", callback_data="github"),
        InlineKeyboardButton("Pull requests", callback_data="prs"),
    ], [
        InlineKeyboardButton("Claude tasks", callback_data="tasks"),
        InlineKeyboardButton("Claude usage", callback_data="claude"),
    ], [
        InlineKeyboardButton("About", callback_data="about"),
        InlineKeyboardButton("Help", callback_data="help"),
    ]])
    name = update.effective_user.first_name
    await update.message.reply_text(f"Hi {name}! Choose an option:", reply_markup=keyboard)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(HELP_TEXT)


async def add(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        if not context.args:
            raise ValueError
        total = sum(float(value) for value in context.args)
    except ValueError:
        await update.message.reply_text("Usage: /add 2 3")
        return
    await update.message.reply_text(f"Result: {total:g}")


async def button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    text = HELP_TEXT if query.data == "help" else "I am MyTeamStatAssistant, your developer assistant."
    await query.message.reply_text(text)


async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(update.message.text)


def register(app: Application) -> None:
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("add", add))
    app.add_handler(CallbackQueryHandler(button, pattern="^(about|help)$"))
    app.add_handler(MessageHandler(
        filters.UpdateType.MESSAGE & filters.TEXT & ~filters.COMMAND, echo))
