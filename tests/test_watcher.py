import asyncio
from types import SimpleNamespace

from myteamstat.config import Settings
from myteamstat.database.database import NotificationStore
from myteamstat.github import watcher

ITEM = {"id": "1", "updated_at": "2027-01-01T10:00:00Z", "reason": "mention",
        "repository": {"full_name": "me/app"}, "subject": {"title": "Fix bug"}}


def test_sends_only_new_or_updated(monkeypatch):
    items, messages = [ITEM], []

    async def fake_fetch(*args, **kwargs):
        return items

    async def send_message(chat_id, text):
        messages.append(text)

    monkeypatch.setattr(watcher, "fetch_unread", fake_fetch)
    context = SimpleNamespace(
        bot=SimpleNamespace(send_message=send_message),
        bot_data={"settings": Settings(token="x", owner_id=1, github_token="y"),
                  "store": NotificationStore(":memory:")})

    asyncio.run(watcher.check_github(context))
    asyncio.run(watcher.check_github(context))
    assert len(messages) == 1

    items[0] = {**ITEM, "updated_at": "2027-01-01T11:00:00Z"}
    asyncio.run(watcher.check_github(context))
    assert len(messages) == 2