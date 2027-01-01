"""Sorts tasks and planned steps into the four sections of the task table."""
import time
from dataclasses import dataclass, field
from datetime import datetime

SECTIONS = ("running", "remaining", "done", "failed")
# Rows shown per section; the count beside its name includes the hidden ones
LIMITS = {"running": 8, "remaining": 8, "done": 6, "failed": 4}


@dataclass(frozen=True)
class Row:
    name: str
    note: str = ""
    time: str = ""
    started: str = ""
    steps: tuple[int, int] | None = None  # done and planned


@dataclass(frozen=True)
class Board:
    rows: dict[str, list[Row]]
    counts: dict[str, int]
    updated: str = field(default_factory=lambda: time.strftime("%H:%M:%S"))


def duration(seconds: float) -> str:
    if seconds < 60:
        return f"{max(0, int(seconds))}s"
    minutes = int(seconds // 60)
    days, hours, minutes = minutes // 1440, minutes // 60 % 24, minutes % 60
    parts = [(days, "d"), (hours, "h"), (minutes, "m")]
    return " ".join(f"{value}{unit}" for value, unit in parts if value)


def today() -> int:
    """When this day began, on this device's clock."""
    now = datetime.fromtimestamp(time.time())
    return int(now.replace(hour=0, minute=0, second=0, microsecond=0).timestamp())


def _row(task, progress: dict, show_titles: bool) -> Row:
    note = task["detail"].replace("_", " ")
    if show_titles and task["kind"] == "task" and task["title"]:
        note = f"{task['title']} ({note})" if note else task["title"]
    started = datetime.fromtimestamp(task["started_at"])
    fresh = task["started_at"] >= today()
    return Row(
        name=f"↳ {task['title']}" if task["kind"] == "agent" else f"#{task['id']} {task['project']}",
        note=note,
        time=duration((task["finished_at"] or time.time()) - task["started_at"]),
        started=started.strftime("%H:%M" if fresh else "%d %b"),
        steps=progress.get(task["session_id"])
        if task["kind"] == "task" and task["status"] == "running" else None)


def build_board(store, show_titles: bool) -> Board:
    progress = store.progress()
    running = store.running()
    remaining = store.remaining_steps()
    rows = {
        "running": [_row(task, progress, show_titles) for task in running],
        # Without titles, the number still says how far the plan is
        "remaining": [Row(name=step["title"] if show_titles else f"Step {step['step_id']}",
                          note=step["project"])
                      for step in remaining],
    }
    counts = {"running": sum(task["kind"] == "task" for task in running),
              "remaining": len(remaining)}
    for status in ("done", "failed"):
        rows[status] = [_row(task, progress, show_titles)
                        for task in store.recent(status, LIMITS[status])]
        counts[status] = store.count_since(status, today())
    return Board({name: rows[name][:LIMITS[name]] for name in SECTIONS}, counts)
