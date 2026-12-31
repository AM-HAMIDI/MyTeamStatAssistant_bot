"""Only the owner, in a private chat, may use the bot."""
import logging

from telegram import Update
from telegram.ext import Application, ApplicationHandlerStop, ContextTypes, TypeHandler

log = logging.getLogger(__name__)


def is_allowed(update: Update, owner_id: int | None) -> bool:
    user, chat = update.effective_user, update.effective_chat
    return bool(user and chat and user.id == owner_id and chat.type == "private")


def register(app: Application, owner_id: int | None) -> None:
    async def gate(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not is_allowed(update, owner_id):
            user = update.effective_user
            log.warning("Blocked user id %s", user.id if user else None)
            raise ApplicationHandlerStop

    # group -1 runs before every other handler
    app.add_handler(TypeHandler(Update, gate), group=-1)
