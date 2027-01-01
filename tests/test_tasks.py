import os
import subprocess
from html import unescape

import pytest

from myteamstat.agent.claude import process, recorder, watcher
from myteamstat.agent.claude.board import LIMITS, build_board
from myteamstat.agent.claude.messages import format_board
from myteamstat.config import Settings
from myteamstat.images.task_table import draw_task_table
from myteamstat.themes import load_theme


@pytest.fixture
def send(claude):
    """Report a Claude Code event, as its hooks do."""
    def report(event, session="s", **extra):
        recorder.record_hook({"hook_event_name": event, "session_id": session,
                              "cwd": "/home/me/app", **extra}, claude.store)
    return report


def table(claude, titles=False):
    return format_board(build_board(claude.store, titles), load_theme().icons)


def test_finished_task_is_announced_once(claude, send):
    send("UserPromptSubmit", prompt="secret plan")
    claude.check()
    assert claude.messages == [] and "Running</b>: 1" in table(claude)
    claude.clock.value += 600
    send("Stop")
    claude.check()
    claude.check()
    assert claude.messages == ["✅ Task #1 finished in app (10m)."]
    assert "Done</b>: 1" in table(claude) and "Running</b>: 0" in table(claude)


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
    assert "Failed</b>: 1" in table(claude) and reason in table(claude)


def test_interrupted_task_fails_without_an_alert(claude, send):
    send("UserPromptSubmit")
    send("Interrupt", source="user", reason="stop")
    claude.check()
    assert claude.messages == [] and claude.store.running() == []
    assert "interrupted" in table(claude)


def test_queued_prompts_end_together_with_one_alert(claude, send):
    send("UserPromptSubmit")
    send("UserPromptSubmit")
    assert len(claude.store.running()) == 2
    send("Stop")
    claude.check()
    assert claude.messages == ["✅ Task #2 finished in app (0s)."]
    assert "Done</b>: 2" in table(claude)


def test_task_waits_for_its_background_subagents(claude, send):
    send("UserPromptSubmit")
    send("Stop", background_tasks=[{"id": "1", "type": "subagent", "status": "running"}])
    assert len(claude.store.running()) == 1
    send("Stop", background_tasks=[{"id": "2", "type": "shell", "status": "running"}])
    assert claude.store.running() == []


def test_planned_steps_show_progress_and_what_remains(claude, send):
    send("UserPromptSubmit")
    send("TaskCreated", task_id="1", task_subject="Read code")
    send("TaskCreated", task_id="2", task_subject="Write tests")
    send("TaskCompleted", task_id="1")
    board = build_board(claude.store, show_titles=True)
    assert board.rows["running"][0].steps == (1, 2)
    assert [row.name for row in board.rows["remaining"]] == ["Write tests"]
    assert "Write tests" not in table(claude)  # hidden unless titles are allowed
    send("SessionEnd")
    assert build_board(claude.store, True).counts["remaining"] == 0


def test_finished_plan_does_not_count_for_the_next_task(claude, send):
    send("UserPromptSubmit")
    send("TaskCreated", task_id="1", task_subject="Read code")
    send("TaskCompleted", task_id="1")
    send("Stop")
    send("UserPromptSubmit")
    assert build_board(claude.store, True).rows["running"][0].steps is None


def test_totals_count_only_today(claude, send):
    send("UserPromptSubmit")
    send("Stop")
    claude.clock.value += 2 * 86400
    board = build_board(claude.store, False)
    assert board.counts["done"] == 0 and len(board.rows["done"]) == 1


def test_sessions_are_independent(claude, send):
    send("UserPromptSubmit", session="a")
    send("UserPromptSubmit", session="b")
    send("Stop", session="a")
    assert [task["session_id"] for task in claude.store.running()] == ["b"]


def test_subagents_are_listed_without_an_alert(claude, send):
    send("UserPromptSubmit")
    send("SubagentStart", agent_id="1", agent_type="Explore")
    assert "↳ Explore" in table(claude) and "Running</b>: 1" in table(claude)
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
    assert claude.messages == [] and "#1 app" in table(claude)


def test_waiting_for_you(claude, send):
    send("Notification", notification_type="idle_prompt")
    send("Notification", notification_type="permission_prompt")
    claude.check()
    claude.check()
    assert claude.messages == ["✋ Claude is waiting for you in app."]


def test_full_table_fits_in_one_message_and_draws(claude, send):
    for number in range(60):
        send("UserPromptSubmit", session=str(number), prompt="<&>" * 40)
        send("TaskCreated", session=str(number), task_id="1", task_subject="<&>" * 40)
        if number % 3:
            send("Stop" if number % 3 == 1 else "StopFailure", session=str(number))
    board = build_board(claude.store, True)
    assert {name: len(rows) for name, rows in board.rows.items()} == LIMITS
    # Telegram counts the text that remains after reading the HTML
    assert len(unescape(format_board(board, load_theme().icons))) < 4096
    assert draw_task_table(board, load_theme()).startswith(b"\x89PNG")
