import asyncio
from datetime import time
from types import SimpleNamespace

import httpx
import pytest
from telegram.error import NetworkError

from myteamstat import summary
from myteamstat.bot import build_app
from myteamstat.config import Settings, read_time
from myteamstat.example import example_summary
from myteamstat.handlers import summary as handler
from myteamstat.images.summary import draw_summary
from myteamstat.themes import load_theme


def work(claude, project, seconds, status="done"):
    claude.store.start_task(project, project)
    claude.clock.value += seconds
    claude.store.finish_task(project, status)


def build(claude, github=None):
    return asyncio.run(summary.build_summary(claude.store, github))


def test_day_is_added_up_per_project(claude):
    work(claude, "old", 50)
    claude.clock.value += 2 * 86400
    work(claude, "small", 60)
    work(claude, "big", 600)
    work(claude, "big", 300, "failed")
    day = build(claude)
    assert (day.done, day.failed, day.seconds) == (2, 1, 960)
    assert [(p.name, p.tasks, p.seconds) for p in day.projects] == [("big", 2, 900), ("small", 1, 60)]
    assert day.github == {}


def test_one_failed_github_request_keeps_the_rest(claude, monkeypatch):
    async def two(*args):
        return [1, 2]

    async def many(*args):
        return [1] * summary.LIMIT

    async def broken(*args):
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(summary, "fetch_incoming", two)
    monkeypatch.setattr(summary, "fetch_mine", many)
    monkeypatch.setattr(summary, "fetch_refused", broken)
    monkeypatch.setattr(summary, "fetch_unread", two)
    assert build(claude, object()).github == {
        "incoming": "2", "mine": "50+", "refused": "?", "unread": "2"}


def test_text_and_picture(claude):
    text = summary.format_summary(example_summary(), load_theme().icons)
    for part in ("9 tasks done", "my-app: 1h 48m, tasks: 5", "5-hour: 62%", "waiting for you: 2"):
        assert part in text
    assert draw_summary(example_summary(), load_theme()).startswith(b"\x89PNG")
    assert draw_summary(build(claude), load_theme()).startswith(b"\x89PNG")  # an empty day


def test_button_sends_a_picture(bot):
    assert [call[0] for call in bot.send("📊 Summary")] == ["sendPhoto"]


def test_daily_time(tmp_path):
    assert read_time("") is None and read_time("21:00") == time(21)
    with pytest.raises(SystemExit):
        read_time("9 pm")
    app = build_app(Settings(token="1:x", owner_id=1, db_path=tmp_path / "t.db", summary_time=time(21)))
    job = app.job_queue.get_jobs_by_name("send_daily")[0]
    assert job.job.trigger.timezone is not None and job.job.misfire_grace_time is None


def test_failed_daily_summary_is_tried_again(claude):
    async def offline(*args, **kwargs):
        raise NetworkError("offline")

    later = []
    claude.context.bot = SimpleNamespace(send_photo=offline)
    claude.context.job_queue = SimpleNamespace(run_once=lambda *job: later.append(job))
    asyncio.run(handler.send_daily(claude.context))
    assert later == [(handler.send_daily, handler.RETRY_SECONDS)]
