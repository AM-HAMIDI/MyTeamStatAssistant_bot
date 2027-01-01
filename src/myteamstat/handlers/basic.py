"""Basic commands: start, help, add and echo, and the main buttons."""
from telegram import KeyboardButton, ReplyKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from myteamstat import __version__
from myteamstat.themes import Theme, current_theme

COMMANDS = [
    ("tasks", "Table of Claude tasks"),
    ("github", "Pull requests, notifications and invitations"),
    ("claude", "Claude usage and reset times"),
    ("summary", "Your day: tasks, usage and GitHub"),
    ("prs", "Pull requests: comment, approve, merge"),
    ("notifications", "Unread GitHub notifications"),
    ("theme", "Change colors, icons and buttons"),
    ("add", "Add numbers, for example /add 2 3"),
    ("start", "Show the buttons"),
    ("help", "List commands"),
]
HELP_TEXT = "\n".join(f"/{name} - {text}" for name, text in COMMANDS) \
    + f"\nSend any other text and I will repeat it.\n\nVersion {__version__}"

# The main buttons, in rows. A theme decides their icons and colors.
ROWS = [["Tasks", "GitHub", "Claude"], ["Summary", "Theme", "Help"]]


def main_buttons(theme: Theme) -> ReplyKeyboardMarkup:
    def key(label: str) -> KeyboardButton:
        look = theme.buttons[label.lower()]
        return KeyboardButton(f"{look['icon']} {label}", style=look.get("style"))

    return ReplyKeyboardMarkup([[key(label) for label in row] for row in ROWS],
                               resize_keyboard=True, is_persistent=True)


def button(name: str) -> filters.BaseFilter:
    """Matches a press of a main button, or its name typed by hand."""
    return filters.UpdateType.MESSAGE & filters.Regex(rf"(?i)^\W*{name}$")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    name = update.effective_user.first_name
    await update.message.reply_text(f"Hi {name}! Choose a button below.",
                                    reply_markup=main_buttons(current_theme(context.bot_data)))


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(HELP_TEXT, reply_markup=main_buttons(current_theme(context.bot_data)))


async def add(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        if not context.args:
            raise ValueError
        total = sum(float(value) for value in context.args)
    except ValueError:
        await update.message.reply_text("Usage: /add 2 3")
        return
    await update.message.reply_text(f"Result: {total:g}")


async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(update.message.text)


def register(app: Application) -> None:
    # Commands are for new messages only, so editing an old one does nothing
    new = filters.UpdateType.MESSAGE
    app.add_handler(CommandHandler("start", start, new))
    app.add_handler(CommandHandler("help", help_command, new))
    app.add_handler(CommandHandler("add", add, new))
    app.add_handler(MessageHandler(button("help"), help_command))
    app.add_handler(MessageHandler(new & filters.TEXT & ~filters.COMMAND, echo))
