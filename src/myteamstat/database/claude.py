"""What Claude Code reported. The recorder writes here; the bot reads and sends."""
import sqlite3
import time

from myteamstat.database.database import Store

# Reset times of one usage window may differ slightly between reports
SAME_WINDOW_SECONDS = 600
KEEP_TASKS = 200


class ClaudeStore(Store):
    # claude_tasks.kind is "task" (one prompt you sent) or "agent" (a subagent)
    # claude_tasks.status is "running", "done" or "failed"
    SCHEMA = """
    CREATE TABLE IF NOT EXISTS claude_usage (
        window TEXT PRIMARY KEY, used REAL, resets_at INTEGER, notified INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS claude_events (
        id INTEGER PRIMARY KEY, kind TEXT, project TEXT, detail TEXT, created_at INTEGER);
    CREATE TABLE IF NOT EXISTS claude_tasks (
        id INTEGER PRIMARY KEY, kind TEXT, session_id TEXT, agent_id TEXT, project TEXT,
        title TEXT, process TEXT, status TEXT DEFAULT 'running', detail TEXT DEFAULT '',
        started_at INTEGER, finished_at INTEGER, announced INTEGER DEFAULT 0);
    DROP TABLE IF EXISTS claude_turns;
    """

    # Usage windows

    def record_usage(self, window: str, used: float, resets_at: int) -> None:
        if resets_at <= time.time():
            return  # an idle session repeating old data
        with self.connection:
            self.connection.execute("BEGIN IMMEDIATE")
            old = self.connection.execute(
                "SELECT * FROM claude_usage WHERE window = ?", (window,)).fetchone()
            if old and resets_at < old["resets_at"] - SAME_WINDOW_SECONDS:
                return
            if old and resets_at <= old["resets_at"] + SAME_WINDOW_SECONDS:
                self.connection.execute(
                    "UPDATE claude_usage SET used = MAX(used, ?) WHERE window = ?", (used, window))
                return
            if old and not old["notified"]:
                # A new window began before the bot announced the end of the old one
                self._add_event("reset", "", window)
            self.connection.execute(
                "INSERT OR REPLACE INTO claude_usage VALUES (?, ?, ?, 0)",
                (window, used, resets_at))

    def usage(self) -> list[sqlite3.Row]:
        return self.connection.execute("SELECT * FROM claude_usage ORDER BY window").fetchall()

    def due_resets(self) -> list[sqlite3.Row]:
        return [row for row in self.usage()
                if not row["notified"] and row["resets_at"] <= time.time()]

    def mark_reset_sent(self, row: sqlite3.Row) -> None:
        with self.connection:
            self.connection.execute(
                "UPDATE claude_usage SET notified = 1 WHERE window = ? AND resets_at = ?",
                (row["window"], row["resets_at"]))

    # Tasks

    def start_task(self, session_id: str, project: str, title: str = "",
                   process: str | None = None) -> None:
        with self.connection:
            # Claude Code reports nothing when you press Esc. The next prompt reveals it.
            self._finish("session_id = ? AND kind = 'task'", (session_id,),
                         "failed", "interrupted", announced=1)
            self._add_task("task", session_id, None, project, title, process)
            self.connection.execute(
                "DELETE FROM claude_tasks WHERE status != 'running' AND id <= "
                "(SELECT MAX(id) FROM claude_tasks) - ?", (KEEP_TASKS,))

    def start_agent(self, session_id: str, agent_id: str, project: str, title: str,
                    process: str | None = None) -> None:
        with self.connection:
            self._add_task("agent", session_id, agent_id, project, title, process)

    def finish_task(self, session_id: str, status: str = "done", detail: str = "") -> None:
        with self.connection:
            self._finish("session_id = ? AND kind = 'task'", (session_id,), status, detail)

    def finish_agent(self, session_id: str, agent_id: str) -> None:
        with self.connection:
            self._finish("session_id = ? AND agent_id = ?", (session_id, agent_id), "done", "")

    def end_session(self, session_id: str) -> None:
        """Whatever still runs when its session closes did not finish."""
        with self.connection:
            self._finish("session_id = ?", (session_id,), "failed", "session closed")

    def fail_task(self, task_id: int, detail: str) -> None:
        with self.connection:
            self._finish("id = ?", (task_id,), "failed", detail)

    def running(self) -> list[sqlite3.Row]:
        return self.connection.execute(
            "SELECT * FROM claude_tasks WHERE status = 'running' ORDER BY id").fetchall()

    def recent(self, limit: int = 10) -> list[sqlite3.Row]:
        """Finished tasks, newest first."""
        return self.connection.execute(
            "SELECT * FROM claude_tasks WHERE status != 'running' "
            "ORDER BY finished_at DESC, id DESC LIMIT ?", (limit,)).fetchall()

    def unannounced(self) -> list[sqlite3.Row]:
        """Finished tasks without an alert. Subagents are only shown in the table."""
        return self.connection.execute(
            "SELECT * FROM claude_tasks WHERE kind = 'task' AND status != 'running' "
            "AND NOT announced ORDER BY finished_at, id").fetchall()

    def mark_announced(self, task_id: int) -> None:
        with self.connection:
            self.connection.execute(
                "UPDATE claude_tasks SET announced = 1 WHERE id = ?", (task_id,))

    def _add_task(self, kind, session_id, agent_id, project, title, process) -> None:
        self.connection.execute(
            "INSERT INTO claude_tasks (kind, session_id, agent_id, project, title, process, "
            "started_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (kind, session_id, agent_id, project, title, process, int(time.time())))

    def _finish(self, where: str, values: tuple, status: str, detail: str,
                announced: int = 0) -> None:
        self.connection.execute(
            "UPDATE claude_tasks SET status = ?, detail = ?, finished_at = ?, announced = ? "
            f"WHERE status = 'running' AND {where}",
            (status, detail, int(time.time()), announced, *values))

    # Other alerts waiting to be sent

    def _add_event(self, kind: str, project: str, detail: str) -> None:
        self.connection.execute(
            "INSERT INTO claude_events (kind, project, detail, created_at) VALUES (?, ?, ?, ?)",
            (kind, project, detail, int(time.time())))

    def add_event(self, kind: str, project: str, detail: str = "") -> None:
        with self.connection:
            self._add_event(kind, project, detail)

    def events(self) -> list[sqlite3.Row]:
        return self.connection.execute("SELECT * FROM claude_events ORDER BY id").fetchall()

    def delete_event(self, event_id: int) -> None:
        with self.connection:
            self.connection.execute("DELETE FROM claude_events WHERE id = ?", (event_id,))
