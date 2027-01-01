import asyncio
import time
from datetime import datetime, timezone
from types import SimpleNamespace

import httpx
import pytest
from telegram import Bot, CallbackQuery, Chat, Message, MessageEntity, Update, User

from myteamstat.agent.claude import watcher
from myteamstat.bot import build_app
from myteamstat.config import Settings
from myteamstat.database.claude import ClaudeStore
from myteamstat.database.settings import SettingsStore
from myteamstat import summary
from myteamstat.handlers import github


@pytest.fixture(autouse=True)
def no_system_proxy(monkeypatch):
    """Keep tests independent of the proxy variables in your shell."""
    for name in ("ALL_PROXY", "HTTP_PROXY", "HTTPS_PROXY"):
        monkeypatch.delenv(name, raising=False)
        monkeypatch.delenv(name.lower(), raising=False)


@pytest.fixture
def clock(monkeypatch):
    now = SimpleNamespace(value=1_000_000)
    monkeypatch.setattr(time, "time", lambda: now.value)
    return now


@pytest.fixture
def claude(clock):
    store, messages = ClaudeStore(":memory:"), []

    async def send_message(chat_id, text):
        messages.append(text)

    context = SimpleNamespace(
        bot=SimpleNamespace(send_message=send_message),
        bot_data={"settings": Settings(token="x", owner_id=1), "claude_store": store,
                  "settings_store": SettingsStore(":memory:")})
    return SimpleNamespace(store=store, messages=messages, context=context, clock=clock,
                           check=lambda: asyncio.run(watcher.check_claude(context)))


OWNER = User(1, "Sam", is_bot=False)


@pytest.fixture
def bot(tmp_path, monkeypatch):
    """Sends real updates through the whole app and collects its answers."""
    calls = []

    async def fake_post(self, endpoint, data, *args, **kwargs):
        calls.append((endpoint, data))
        return True if endpoint in ("sendChatAction", "answerCallbackQuery") else {
            "message_id": 9, "date": 0, "chat": {"id": 1, "type": "private"}, "text": "x"}

    async def fetch(*args, **kwargs):
        return []

    async def no_scope(*args, **kwargs):
        raise httpx.HTTPStatusError("", request=None, response=httpx.Response(404))

    monkeypatch.setattr(Bot, "_post", fake_post)
    async def nothing_refused(*args):
        return [], []

    for module in (github, summary):
        for name in ("fetch_incoming", "fetch_mine", "fetch_unread"):
            monkeypatch.setattr(module, name, fetch)
    monkeypatch.setattr(summary, "fetch_refused", nothing_refused)
    monkeypatch.setattr(github, "fetch_invitations", no_scope)
    app = build_app(Settings(token="123:TEST", owner_id=1, github_token="abc",
                             db_path=tmp_path / "test.db"))
    app._initialized = True
    app.bot._bot_user = User(99, "Bot", is_bot=True, username="test_bot")

    def process(**update):
        calls.clear()
        asyncio.run(app.process_update(Update(1, **update)))
        return [(name, data) for name, data in calls
                if name in ("sendMessage", "editMessageText", "sendPhoto", "editMessageMedia")]

    def message(text, user=OWNER, reply_to=None):
        entities = [MessageEntity("bot_command", 0, len(text.split()[0]))] if text[0] == "/" else []
        chat = Chat(1, "private")
        chat.set_bot(app.bot)
        item = Message(5, datetime.now(timezone.utc), chat, from_user=user, text=text, entities=entities,
                       reply_to_message=reply_to)
        item.set_bot(app.bot)
        return item

    def send(text, user=OWNER, answer_to=None):
        """`answer_to` is the text of an earlier message from the bot."""
        asked = message(answer_to, app.bot.bot) if answer_to else None
        return process(message=message(text, user, asked))

    def press(data):
        query = CallbackQuery("1", OWNER, "1", data=data, message=message("old"))
        query.set_bot(app.bot)
        return process(callback_query=query)

    return SimpleNamespace(app=app, send=send, press=press)
