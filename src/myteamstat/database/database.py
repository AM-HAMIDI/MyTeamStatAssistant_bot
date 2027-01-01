"""The SQLite file shared by the bot and the Claude Code recorder.

Each file in migrations/ changes the tables once, in order of its number.
To change the database, add a new file; never edit one that was released.
Standard library only: Claude Code hooks import this package on every event.
"""
import sqlite3
from pathlib import Path

MIGRATIONS = Path(__file__).parent / "migrations"
BUSY_SECONDS = 5


def connect(path: Path | str) -> sqlite3.Connection:
    connection = sqlite3.connect(path, timeout=BUSY_SECONDS)
    connection.row_factory = sqlite3.Row
    migrate(connection)
    return connection


def _version(connection: sqlite3.Connection) -> int:
    return connection.execute("PRAGMA user_version").fetchone()[0]


def migrate(connection: sqlite3.Connection) -> None:
    files = sorted(MIGRATIONS.glob("*.sql"))
    if _version(connection) >= len(files):
        return
    with connection:
        # The bot and a hook may start together; only one of them may migrate
        connection.execute("BEGIN IMMEDIATE")
        for number, file in enumerate(files[_version(connection):], _version(connection) + 1):
            for statement in file.read_text(encoding="utf-8").split(";"):
                connection.execute(statement)
            connection.execute(f"PRAGMA user_version = {number}")


class Store:
    def __init__(self, path: Path | str) -> None:
        self.connection = connect(path)
