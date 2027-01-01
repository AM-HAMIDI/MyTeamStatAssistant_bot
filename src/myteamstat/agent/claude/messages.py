"""The text of Claude Code alerts, the task table and the usage summary."""
import time
from html import escape

WINDOW_NAMES = {"five_hour": "5-hour", "seven_day": "weekly"}
ICONS = {"running": "🔄", "done": "✅", "failed": "❌"}
NAME_WIDTH = 16
MAX_ROWS = 30  # Telegram limits the length of a message


def duration(seconds: float) -> str:
    if seconds < 60:
        return f"{max(0, int(seconds))}s"
    minutes = int(seconds // 60)
    days, hours, minutes = minutes // 1440, minutes // 60 % 24, minutes % 60
    parts = [(days, "d"), (hours, "h"), (minutes, "m")]
    return " ".join(f"{value}{unit}" for value, unit in parts if value)


def reset_text(window: str) -> str:
    return f"♻️ Claude usage has reset ({WINDOW_NAMES.get(window, window)} limit)."


def task_text(task, show_title: bool) -> str:
    took = duration(task["finished_at"] - task["started_at"])
    title = f"\n{task['title']}" if show_title and task["title"] else ""
    if task["status"] == "done":
        return f"✅ Task #{task['id']} finished in {task['project']} ({took}).{title}"
    reason = task["detail"].replace("_", " ")
    return f"❌ Task #{task['id']} failed in {task['project']} after {took}: {reason}.{title}"


def format_tasks(running, recent, show_titles: bool) -> str:
    """An HTML message with one row per task, running tasks first."""
    if not running and not recent:
        return ("No Claude tasks yet. Run `myteamstat claude connect`, "
                "then use Claude Code on this device.")
    lines = [f"   {'STATUS':<8}{'TASK':<{NAME_WIDTH}} TIME"]
    for task in [*running, *recent][:MAX_ROWS]:
        name = f"↳ {task['title']}" if task["kind"] == "agent" else f"#{task['id']} {task['project']}"
        if len(name) > NAME_WIDTH:
            name = name[:NAME_WIDTH - 1] + "…"
        took = duration((task["finished_at"] or time.time()) - task["started_at"])
        lines.append(f"{ICONS[task['status']]} {task['status']:<8}{name:<{NAME_WIDTH}} {took}")
        if task["detail"]:
            lines.append(f"   {task['detail'].replace('_', ' ')[:40]}")
        if show_titles and task["kind"] == "task" and task["title"]:
            lines.append(f"   {task['title'][:40]}")
    main = sum(task["kind"] == "task" for task in running)
    return (f"<b>Claude tasks</b>: {main} running\n<pre>{escape(chr(10).join(lines))}</pre>\n"
            f"Updated {time.strftime('%H:%M:%S')}")


def format_usage(rows) -> str:
    if not rows:
        return ("No Claude usage data yet. Run `myteamstat claude connect`, "
                "then use Claude Code in a terminal.")
    lines = []
    for row in rows:
        name, left = WINDOW_NAMES.get(row["window"], row["window"]), row["resets_at"] - time.time()
        lines.append(f"• {name}: {row['used']:.0f}% used, resets in {duration(left)}"
                     if left > 0 else f"• {name}: reset, not used since")
    return "Claude usage, as last reported:\n" + "\n".join(lines)
