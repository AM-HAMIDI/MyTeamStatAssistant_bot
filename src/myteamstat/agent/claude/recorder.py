"""Run by Claude Code: saves its hook and status line data for the bot.

Standard library only, never talks to the network, and never fails loudly,
so it cannot slow down or block a Claude Code session.
"""
import json
import sys
from pathlib import Path

from myteamstat.agent.claude.process import find_claude
from myteamstat.database.claude import ClaudeStore
from myteamstat.paths import DB_FILE

WINDOWS = {"five_hour": "5h", "seven_day": "7d"}
NEEDS_YOU = ("permission_prompt", "elicitation_dialog")
TITLE_LENGTH = 60
WAKES_CLAUDE = ("subagent", "workflow", "teammate")


def record_status(data: dict, store: ClaudeStore) -> str:
    """Save usage and return the text Claude Code shows as its status line."""
    parts = [(data.get("model") or {}).get("display_name") or "Claude"]
    limits = data.get("rate_limits") or {}
    for window, label in WINDOWS.items():
        limit = limits.get(window) or {}
        used, resets_at = limit.get("used_percentage"), limit.get("resets_at")
        if used is None or resets_at is None:
            continue
        store.record_usage(window, float(used), int(resets_at))
        parts.append(f"{label}: {used:.0f}%")
    return " | ".join(parts)


def record_hook(data: dict, store: ClaudeStore) -> None:
    event, session = data.get("hook_event_name"), data.get("session_id", "")
    project = Path(data.get("cwd") or "unknown").name
    if event == "UserPromptSubmit":
        # Only the start of the prompt is kept, and only on this computer
        title = " ".join(str(data.get("prompt") or "").split())[:TITLE_LENGTH]
        store.start_task(session, project, title, find_claude())
    elif event == "Stop":
        # With subagents still at work, Claude continues by itself when they finish
        if not any(task.get("type") in WAKES_CLAUDE for task in data.get("background_tasks") or []):
            store.finish_task(session)
    elif event == "Interrupt":
        store.interrupt(session)
    elif event == "TaskCreated":
        store.plan_step(session, str(data.get("task_id")), project,
                        str(data.get("task_subject") or "")[:TITLE_LENGTH])
    elif event == "TaskCompleted":
        store.finish_step(session, str(data.get("task_id")))
    elif event == "StopFailure":
        store.finish_task(session, "failed", str(data.get("error") or "unknown error"))
    elif event == "SubagentStart":
        store.start_agent(session, str(data.get("agent_id")), project,
                          str(data.get("agent_type") or "agent"), find_claude())
    elif event == "SubagentStop":
        store.finish_agent(session, str(data.get("agent_id")))
    elif event == "SessionEnd":
        store.end_session(session)
    elif event == "Notification" and data.get("notification_type") in NEEDS_YOU:
        store.add_event("waiting", project)


def record(status_line: bool) -> None:
    try:
        # Bytes, because Windows would guess the wrong text encoding
        data = json.loads(sys.stdin.buffer.read())
        store = ClaudeStore(DB_FILE)
        if status_line:
            print(record_status(data, store))
        else:
            record_hook(data, store)
    except Exception as error:  # a broken recorder must not disturb Claude Code
        print("Claude" if status_line else f"myteamstat: {error!r}",
              file=sys.stdout if status_line else sys.stderr)


if __name__ == "__main__":  # the command used before version 0.8
    record(status_line=sys.argv[1:] == ["status"])
