import sys

import pytest
from telegram import User

from myteamstat import __version__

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


@pytest.mark.parametrize("name", ["tasks", "summary", "github", "claude", "prs", "notifications"])
def test_refresh_updates_the_same_message(bot, name):
    expected = "editMessageMedia" if name in ("tasks", "summary") else "editMessageText"
    assert [call[0] for call in bot.press(f"refresh:{name}")] == [expected]


@pytest.mark.parametrize("text", ["📋 Tasks", "/tasks"])
def test_tasks_are_a_picture(bot, text):
    assert [call[0] for call in bot.send(text)] == ["sendPhoto"]


def test_tasks_are_text_without_pillow(bot, monkeypatch):
    monkeypatch.setitem(sys.modules, "myteamstat.images.task_table", None)
    answers = bot.send("/tasks")
    assert answers[0][0] == "sendMessage" and "Claude tasks" in answers[0][1]["text"]


def test_help_shows_the_version(bot):
    assert bot.send("/help")[0][1]["text"].endswith(f"Version {__version__}")


def test_strangers_get_no_answer(bot):
    assert bot.send("📋 Tasks", User(2, "Eve", is_bot=False)) == []


def test_both_timers_are_on(bot):
    assert len(bot.app.job_queue.jobs()) == 2  # GitHub and Claude
