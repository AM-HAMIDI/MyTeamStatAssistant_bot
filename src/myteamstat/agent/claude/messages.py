"""The text of Claude Code alerts, the task table and the usage summary."""
import time
from html import escape

from myteamstat.agent.claude.board import SECTIONS, Board, duration

WINDOW_NAMES = {"five_hour": "5-hour", "seven_day": "weekly"}


def reset_text(window: str, icons: dict) -> str:
    return f"{icons['reset']} Claude usage has reset ({WINDOW_NAMES.get(window, window)} limit)."


def warning_text(row, icons: dict) -> str:
    name = WINDOW_NAMES.get(row["window"], row["window"])
    return (f"{icons['warning']} You used {row['used']:.0f}% of your {name} Claude limit. "
            f"It resets in {duration(row['resets_at'] - time.time())}.")


def task_text(task, show_title: bool, icons: dict) -> str:
    took = duration(task["finished_at"] - task["started_at"])
    title = f"\n{task['title']}" if show_title and task["title"] else ""
    if task["status"] == "done":
        return f"{icons['done']} Task #{task['id']} finished in {task['project']} ({took}).{title}"
    reason = task["detail"].replace("_", " ")
    return f"{icons['failed']} Task #{task['id']} failed in {task['project']} after {took}: {reason}.{title}"


def format_board(board: Board, icons: dict) -> str:
    """The task table as HTML text, for devices that cannot draw the image."""
    parts = [f"<b>Claude tasks</b>, updated {board.updated}"]
    for section in SECTIONS:
        parts.append(f"{icons[section]} <b>{section.capitalize()}</b>: {board.counts[section]}")
        lines = []
        for row in board.rows[section]:
            steps = f" {row.steps[0]}/{row.steps[1]}" if row.steps else ""
            lines.append(f"{row.name[:22]:<22} {row.time}{steps}".rstrip())
            if row.note:
                lines.append(f"  {row.note[:40]}")
        if lines:
            parts.append(f"<pre>{escape(chr(10).join(lines))}</pre>")
    return "\n".join(parts)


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
