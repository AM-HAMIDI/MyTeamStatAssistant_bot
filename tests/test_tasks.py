import os
import subprocess

import pytest

from myteamstat.agent.claude import process, recorder, watcher
from myteamstat.agent.claude.messages import format_tasks
from myteamstat.config import Settings


@pytest.fixture
def send(claude):
    """Report a Claude Code event, as its hooks do."""
    def report(event, session="s", **extra):
        recorder.record_hook({"hook_event_name": event, "session_id": session,
                              "cwd": "/home/me/app", **extra}, claude.store)
    return report


def table(claude, titles=False):
    return format_tasks(claude.store.running(), claude.store.recent(), titles)


def test_finished_task_is_announced_once(claude, send):
    send("UserPromptSubmit", prompt="secret plan")
    claude.check()
    assert claude.messages == [] and "1 running" in table(claude)
    claude.clock.value += 600
    send("Stop")
    claude.check()
    claude.check()
    assert claude.messages == ["✅ Task #1 finished in app (10m)."]
    assert "✅ done" in table(claude) and "0 running" in table(claude)


def test_prompt_is_shown_only_when_allowed(claude, send):
    send("UserPromptSubmit", prompt="fix <b> tag")
    assert "fix" not in table(claude)
    assert "fix &lt;b&gt; tag" in table(claude, titles=True)
    claude.context.bot_data["settings"] = Settings(token="x", owner_id=1, claude_show_titles=True)
    send("Stop")
    claude.check()
    assert "fix <b> tag" in claude.messages[0]


def test_short_tasks_can_be_silenced(claude, send):
    claude.context.bot_data["settings"] = Settings(token="x", owner_id=1, claude_min_seconds=60)
    send("UserPromptSubmit")
    claude.clock.value += 30
    send("Stop")
    claude.check()
    assert claude.messages == [] and "30s" in table(claude)


@pytest.mark.parametrize("event, extra, reason", [
    ("StopFailure", {"error": "rate_limit"}, "rate limit"),
    ("SessionEnd", {"reason": "other"}, "session closed")])
def test_failed_task(claude, send, event, extra, reason):
    send("UserPromptSubmit")
    claude.clock.value += 120
    send(event, **extra)
    claude.check()
    assert claude.messages == [f"❌ Task #1 failed in app after 2m: {reason}."]
    assert "❌ failed" in table(claude)


def test_replaced_task_fails_without_an_alert(claude, send):
    send("UserPromptSubmit")
    send("UserPromptSubmit")
    claude.check()
    assert claude.messages == []
    assert len(claude.store.running()) == 1 and "replaced by next prompt" in table(claude)


def test_sessions_are_independent(claude, send):
    send("UserPromptSubmit", session="a")
    send("UserPromptSubmit", session="b")
    send("Stop", session="a")
    assert [task["session_id"] for task in claude.store.running()] == ["b"]


def test_subagents_are_listed_without_an_alert(claude, send):
    send("UserPromptSubmit")
    send("SubagentStart", agent_id="1", agent_type="Explore")
    assert "↳ Explore" in table(claude) and "1 running" in table(claude)
    send("SubagentStop", agent_id="1")
    send("SubagentStop", agent_id="never started")
    claude.check()
    assert claude.messages == [] and len(claude.store.running()) == 1


linux_only = pytest.mark.skipif(not os.path.exists("/proc/self/stat"), reason="needs /proc")


@linux_only
def test_task_of_a_dead_process_fails(claude, monkeypatch):
    child = subprocess.Popen(["sleep", "60"])
    identity = f"{child.pid}:{process._stat(child.pid)[1][19]}"
    claude.store.start_task("s", "app", process=identity)
    claude.check()
    assert len(claude.store.running()) == 1
    child.kill()
    child.wait()
    claude.check()
    assert "stopped unexpectedly" in claude.messages[0]


@linux_only
def test_reused_process_id_is_not_alive():
    assert not process.is_alive(f"{os.getpid()}:1")


def test_old_alerts_are_dropped_but_stay_in_the_table(claude, send):
    send("UserPromptSubmit")
    send("Notification", notification_type="permission_prompt")
    send("Stop")
    claude.clock.value += watcher.STALE_SECONDS + 1
    claude.check()
    assert claude.messages == [] and "✅ done" in table(claude)


def test_waiting_for_you(claude, send):
    send("Notification", notification_type="idle_prompt")
    send("Notification", notification_type="permission_prompt")
    claude.check()
    claude.check()
    assert claude.messages == ["✋ Claude is waiting for you in app."]


def test_long_table_fits_in_one_message(claude, send):
    for number in range(30):
        send("UserPromptSubmit", session=str(number), prompt="<&>" * 40)
        send("Stop", session=str(number))
    assert len(table(claude, titles=True)) < 4096
