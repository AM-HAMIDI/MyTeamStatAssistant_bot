import asyncio
import sys
from datetime import datetime, timezone
from types import SimpleNamespace

import httpx
import pytest
from telegram import Bot, CallbackQuery, Chat, Message, MessageEntity, Update, User

from myteamstat.bot import build_app
from myteamstat.config import Settings
from myteamstat.handlers import github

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
    monkeypatch.setattr(github, "fetch_incoming", fetch)
    monkeypatch.setattr(github, "fetch_unread", fetch)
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

    def message(text, user=OWNER):
        entities = [MessageEntity("bot_command", 0, len(text.split()[0]))] if text[0] == "/" else []
        chat = Chat(1, "private")
        chat.set_bot(app.bot)
        item = Message(5, datetime.now(timezone.utc), chat, from_user=user, text=text, entities=entities)
        item.set_bot(app.bot)
        return item

    def send(text, user=OWNER):
        return process(message=message(text, user))

    def press(data):
        query = CallbackQuery("1", OWNER, "1", data=data, message=message("old"))
        query.set_bot(app.bot)
        return process(callback_query=query)

    return SimpleNamespace(app=app, send=send, press=press)


@pytest.mark.parametrize("text, expected", [
    ("🐙 GitHub", "No open pull requests"), ("🐙 GitHub", "needs the repo:invite scope"),
    ("/github", "No unread GitHub notifications"), ("/prs", "No open pull requests"),
    ("/notifications", "No unread GitHub notifications"),
    ("🤖 Claude", "Running tasks: 0"), ("/claude", "Running tasks: 0"),
    ("❓ Help", "/tasks - "), ("/help", "/tasks - "), ("/start", "Hi Sam"),
    ("/add 2 3", "Result: 5"), ("hello", "hello"), ("my tasks are", "my tasks are")])
def test_every_button_and_command_gives_one_answer(bot, text, expected):
    answers = bot.send(text)
    assert len(answers) == 1 and expected in answers[0][1]["text"]


def test_start_shows_the_main_buttons(bot):
    rows = bot.send("/start")[0][1]["reply_markup"].keyboard
    assert [key.text for key in rows[0]] == ["📋 Tasks", "🐙 GitHub", "🤖 Claude"]


@pytest.mark.parametrize("name", ["tasks", "github", "claude", "prs", "notifications"])
def test_refresh_updates_the_same_message(bot, name):
    expected = "editMessageMedia" if name == "tasks" else "editMessageText"
    assert [call[0] for call in bot.press(f"refresh:{name}")] == [expected]


@pytest.mark.parametrize("text", ["📋 Tasks", "/tasks"])
def test_tasks_are_a_picture(bot, text):
    assert [call[0] for call in bot.send(text)] == ["sendPhoto"]


def test_tasks_are_text_without_pillow(bot, monkeypatch):
    monkeypatch.setitem(sys.modules, "myteamstat.images.task_table", None)
    answers = bot.send("/tasks")
    assert answers[0][0] == "sendMessage" and "Claude tasks" in answers[0][1]["text"]


def test_strangers_get_no_answer(bot):
    assert bot.send("📋 Tasks", User(2, "Eve", is_bot=False)) == []


def test_both_timers_are_on(bot):
    assert len(bot.app.job_queue.jobs()) == 2  # GitHub and Claude
