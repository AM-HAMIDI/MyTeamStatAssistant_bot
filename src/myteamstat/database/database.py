"""The SQLite file shared by the bot and the Claude Code recorder.

Standard library only: Claude Code hooks import this package on every event.
"""
import sqlite3
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parents[3] / "myteamstat.db"


class Store:
    SCHEMA = ""

    def __init__(self, path: Path | str) -> None:
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript(self.SCHEMA)
