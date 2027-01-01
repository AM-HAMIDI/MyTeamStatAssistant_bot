import asyncio
import time
from types import SimpleNamespace

import pytest

from myteamstat.agent.claude import watcher
from myteamstat.config import Settings
from myteamstat.database.claude import ClaudeStore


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
        bot_data={"settings": Settings(token="x", owner_id=1), "claude_store": store})
    return SimpleNamespace(store=store, messages=messages, context=context, clock=clock,
                           check=lambda: asyncio.run(watcher.check_claude(context)))
