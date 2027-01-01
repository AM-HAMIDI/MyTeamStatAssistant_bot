"""Finds out whether a Claude Code process is still alive (Linux only)."""
import os
from pathlib import Path


def _stat(pid: int) -> tuple[str, list[str]]:
    """The name of a process and the /proc fields that follow it."""
    name, _, rest = Path(f"/proc/{pid}/stat").read_text().partition("(")[2].rpartition(")")
    return name, rest.split()


def find_claude() -> str | None:
    """Identify the Claude Code process that started this one, or None if unknown."""
    pid = os.getppid()
    try:
        while pid > 1:
            name, fields = _stat(pid)
            if name == "claude":
                # The start time tells it apart from a later process with the same id
                return f"{pid}:{fields[19]}"
            pid = int(fields[1])
    except (OSError, IndexError, ValueError):
        pass
    return None


def is_alive(process: str) -> bool:
    pid, _, started = process.partition(":")
    try:
        return _stat(int(pid))[1][19] == started
    except FileNotFoundError:
        return False
    except (OSError, IndexError, ValueError):
        return True  # unknown, so do not report a failure
