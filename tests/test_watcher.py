import asyncio
from types import SimpleNamespace

import httpx
import pytest

from myteamstat.config import Settings
from myteamstat.database.github import NotificationStore
from myteamstat.github import watcher

ITEM = {"id": "1", "updated_at": "2027-01-01T10:00:00Z", "reason": "mention",
        "repository": {"full_name": "me/app"}, "subject": {"title": "Fix bug"}}
PR = {"id": "pr:https://github.com/me/app/pull/7", "updated_at": "2027-01-01T10:00:00Z",
      "url": "https://github.com/me/app/pull/7", "repo": "me/app", "number": 7,
      "title": "Add login", "author": "sam"}
INVITE = {"id": "invite:3", "updated_at": "2027-01-01T10:00:00Z", "repo": "org/tool",
          "inviter": "sam", "url": "https://github.com/org/tool/invitations"}


@pytest.fixture
def github(monkeypatch):
    """A fake GitHub. Replace a list with an exception to make that check fail."""
    fake = SimpleNamespace(unread=[], prs=[], invitations=[], messages=[])

    def reader(name):
        async def fetch(*args, **kwargs):
            value = getattr(fake, name)
            if isinstance(value, Exception):
                raise value
            return value
        return fetch

    async def add_branches(pr, *args):
        return {**pr, "head": "sam:login", "base": "main"}

    async def send_message(chat_id, text):
        fake.messages.append(text)

    monkeypatch.setattr(watcher, "fetch_unread", reader("unread"))
    monkeypatch.setattr(watcher, "fetch_incoming", reader("prs"))
    monkeypatch.setattr(watcher, "fetch_invitations", reader("invitations"))
    monkeypatch.setattr(watcher, "add_branches", add_branches)
    context = SimpleNamespace(
        bot=SimpleNamespace(send_message=send_message),
        bot_data={"settings": Settings(token="x", owner_id=1, github_token="y"),
                  "store": NotificationStore(":memory:")})
    fake.check = lambda: asyncio.run(watcher.check_github(context))
    return fake


def test_sends_only_new_or_updated(github):
    github.unread = [ITEM]
    github.check()
    github.check()
    assert len(github.messages) == 1
    github.unread = [{**ITEM, "updated_at": "2027-01-01T11:00:00Z"}]
    github.check()
    assert len(github.messages) == 2


def test_pull_request_is_announced_once(github):
    github.prs = [PR]
    opened = {**ITEM, "updated_at": "2027-01-01T10:00:05Z", "subject": {
        "title": "Add login", "url": "https://api.github.com/repos/me/app/pulls/7"}}
    github.unread = [opened]
    github.check()
    github.check()
    assert len(github.messages) == 1
    assert "sam:login → main" in github.messages[0]

    github.prs = []  # closed, but the notification is still unread
    github.check()
    assert len(github.messages) == 1


def test_later_activity_on_pull_request_is_sent(github):
    github.prs = [PR]
    github.unread = [{**ITEM, "updated_at": "2027-01-01T12:00:00Z", "subject": {
        "title": "Add login", "url": "https://api.github.com/repos/me/app/pulls/7"}}]
    github.check()
    assert len(github.messages) == 2


def test_invitation_is_sent_once(github):
    github.invitations = [INVITE]
    github.check()
    github.check()
    assert len(github.messages) == 1
    assert "sam invited you to org/tool" in github.messages[0]


def test_one_failed_check_does_not_stop_the_others(github):
    github.prs = httpx.ConnectError("offline")
    github.invitations = httpx.HTTPStatusError(
        "no scope", request=httpx.Request("GET", "https://x"), response=httpx.Response(404))
    github.unread = [ITEM]
    github.check()
    assert len(github.messages) == 1
