import json
import os
import subprocess
import sys

import pytest

from myteamstat.agent.claude import messages, recorder, setup
from myteamstat.database.claude import ClaudeStore


def status(used, resets_at, window="five_hour"):
    return {"model": {"display_name": "Opus"},
            "rate_limits": {window: {"used_percentage": used, "resets_at": resets_at}}}


def test_reset_is_announced_once(claude):
    line = recorder.record_status(status(80, claude.clock.value + 3600), claude.store)
    assert line == "Opus | 5h: 80%"
    claude.check()
    assert claude.messages == []
    claude.clock.value += 3601
    claude.check()
    claude.check()
    assert claude.messages == ["♻️ Claude usage has reset (5-hour limit)."]


def test_reset_is_announced_when_next_window_already_started(claude):
    first = claude.clock.value + 3600
    recorder.record_status(status(80, first), claude.store)
    claude.clock.value += 3700
    recorder.record_status(status(1, first + 18000), claude.store)
    claude.check()
    claude.check()
    assert len(claude.messages) == 1


def test_old_session_cannot_overwrite_newer_usage(claude):
    reset = claude.clock.value + 18000
    recorder.record_status(status(50, reset), claude.store)
    recorder.record_status(status(20, reset + 1), claude.store)
    recorder.record_status(status(99, reset - 15000), claude.store)
    row = claude.store.usage()[0]
    assert (row["used"], row["resets_at"]) == (50, reset)


def test_failed_message_is_retried(claude):
    recorder.record_status(status(80, claude.clock.value + 10), claude.store)
    claude.clock.value += 11
    working = claude.context.bot.send_message

    async def offline(chat_id, text):
        raise ConnectionError

    claude.context.bot.send_message = offline
    with pytest.raises(ConnectionError):
        claude.check()
    claude.context.bot.send_message = working
    claude.check()
    assert len(claude.messages) == 1


def test_usage_text(claude):
    assert "No Claude usage data" in messages.format_usage([])
    recorder.record_status(status(42, claude.clock.value + 7500), claude.store)
    assert "5-hour: 42% used, resets in 2h 5m" in messages.format_usage(claude.store.usage())


def test_setup_keeps_other_hooks_and_can_be_undone():
    old = {"model": "x", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "mine"}]}]}}
    new = setup.connect(old)
    assert new["hooks"]["Stop"][0] == old["hooks"]["Stop"][0]
    assert setup.connect(new) == new
    assert setup.disconnect(new) == old


def test_setup_refuses_to_replace_a_status_line():
    with pytest.raises(SystemExit):
        setup.connect({"statusLine": {"type": "command", "command": "mine"}})


def test_setup_replaces_the_old_command():
    command = "/x/python -m myteamstat.agent.claude.recorder"
    old = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": command}]}]},
           "statusLine": {"type": "command", "command": f"{command} status"}}
    assert setup.connect(old) == setup.connect({})


@pytest.mark.parametrize("command", [
    "/opt/myteamstat/myteamstat hook", "'C:/my apps/myteamstat.exe' hook status",
    "/x/python -m myteamstat hook"])
def test_setup_recognizes_its_own_command(command):
    assert setup.OURS.search(command)


def test_recorder_never_fails(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(recorder, "DB_FILE", tmp_path / "missing" / "x.db")
    monkeypatch.setattr(sys, "stdin", open(os.devnull))
    recorder.record(status_line=True)
    assert capsys.readouterr().out == "Claude\n"


def test_hook_command_saves_a_task(tmp_path):
    """The whole path Claude Code uses, in a real process."""
    event = {"hook_event_name": "UserPromptSubmit", "session_id": "s",
             "cwd": "/home/me/پروژه", "prompt": "سلام"}
    subprocess.run([sys.executable, "-m", "myteamstat", "hook"], check=True,
                   input=json.dumps(event, ensure_ascii=False).encode(),
                   env={**os.environ, "MYTEAMSTAT_HOME": str(tmp_path)})
    task = ClaudeStore(tmp_path / "myteamstat.db").running()[0]
    assert (task["project"], task["title"]) == ("پروژه", "سلام")


def test_recorder_needs_only_the_standard_library():
    code = ("import myteamstat.cli, myteamstat.agent.claude.recorder, sys; "
            "print('httpx' in sys.modules, 'telegram' in sys.modules)")
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert result.stdout.split() == ["False", "False"]
