"""What Claude Code reported. The recorder writes here; the bot reads and sends."""
import sqlite3
import time

from myteamstat.database.database import Store

# Reset times of one usage window may differ slightly between reports
SAME_WINDOW_SECONDS = 600
KEEP_TASKS = 500
STEP_SECONDS = 3 * 86400


class ClaudeStore(Store):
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
                "INSERT OR REPLACE INTO claude_usage (window, used, resets_at) VALUES (?, ?, ?)",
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

    def due_warnings(self, levels: tuple[int, ...]) -> list[tuple[sqlite3.Row, int]]:
        """Windows that passed a new level, each with the highest level it passed."""
        due = []
        for row in self.usage():
            level = max((level for level in levels if row["used"] >= level), default=0)
            if level > row["warned"] and row["resets_at"] > time.time():
                due.append((row, level))
        return due

    def mark_warned(self, row: sqlite3.Row, level: int) -> None:
        with self.connection:
            self.connection.execute(
                "UPDATE claude_usage SET warned = ? WHERE window = ? AND resets_at = ?",
                (level, row["window"], row["resets_at"]))

    # Tasks

    def start_task(self, session_id: str, project: str, title: str = "",
                   process: str | None = None) -> None:
        with self.connection:
            # Claude Code reports an interruption, so a task still running here means you
            # queued this prompt. Both end together, and only the newer one sends an alert.
            self.connection.execute(
                "UPDATE claude_tasks SET announced = 1 WHERE session_id = ? "
                "AND kind = 'task' AND status = 'running'", (session_id,))
            # A finished plan belongs to earlier work
            self.connection.execute(
                "DELETE FROM claude_steps WHERE session_id = ? AND NOT EXISTS "
                "(SELECT 1 FROM claude_steps WHERE session_id = ? AND NOT done)",
                (session_id, session_id))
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

    def interrupt(self, session_id: str) -> None:
        """You stopped Claude yourself, so there is no need for an alert."""
        with self.connection:
            self.connection.execute(
                "UPDATE claude_tasks SET announced = 1 WHERE session_id = ? "
                "AND status = 'running'", (session_id,))
            self._finish("session_id = ? AND kind = 'task'", (session_id,), "failed", "interrupted")

    def finish_agent(self, session_id: str, agent_id: str) -> None:
        with self.connection:
            self._finish("session_id = ? AND agent_id = ?", (session_id, agent_id), "done", "")

    def end_session(self, session_id: str) -> None:
        """Whatever still runs when its session closes did not finish."""
        with self.connection:
            self._finish("session_id = ?", (session_id,), "failed", "session closed")
            self._drop_steps(session_id)

    def fail_session(self, session_id: str, detail: str) -> None:
        with self.connection:
            self._finish("session_id = ?", (session_id,), "failed", detail)
            self._drop_steps(session_id)

    def running(self) -> list[sqlite3.Row]:
        return self.connection.execute(
            "SELECT * FROM claude_tasks WHERE status = 'running' ORDER BY id").fetchall()

    def recent(self, status: str, limit: int) -> list[sqlite3.Row]:
        """Newest first. Subagents are only worth a row while they run or when they fail."""
        return self.connection.execute(
            "SELECT * FROM claude_tasks WHERE status = ? AND (kind = 'task' OR status = 'failed') "
            "ORDER BY finished_at DESC, id DESC LIMIT ?", (status, limit)).fetchall()

    def count_since(self, status: str, since: int) -> int:
        return self.connection.execute(
            "SELECT COUNT(*) FROM claude_tasks WHERE status = ? AND finished_at >= ? "
            "AND kind = 'task'", (status, since)).fetchone()[0]

    def projects_since(self, since: int) -> list[sqlite3.Row]:
        """Tasks and working time of each project, longest first."""
        return self.connection.execute(
            "SELECT project, COUNT(*) AS tasks, SUM(finished_at - started_at) AS seconds "
            "FROM claude_tasks WHERE kind = 'task' AND status != 'running' AND finished_at >= ? "
            "GROUP BY project ORDER BY seconds DESC, project", (since,)).fetchall()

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

    def _finish(self, where: str, values: tuple, status: str, detail: str) -> None:
        self.connection.execute(
            "UPDATE claude_tasks SET status = ?, detail = ?, finished_at = ? "
            f"WHERE status = 'running' AND {where}",
            (status, detail, int(time.time()), *values))

    # Planned steps

    def plan_step(self, session_id: str, step_id: str, project: str, title: str) -> None:
        with self.connection:
            self.connection.execute(
                "INSERT OR REPLACE INTO claude_steps (session_id, step_id, project, title, "
                "created_at) VALUES (?, ?, ?, ?, ?)",
                (session_id, step_id, project, title, int(time.time())))

    def finish_step(self, session_id: str, step_id: str) -> None:
        with self.connection:
            self.connection.execute(
                "UPDATE claude_steps SET done = 1 WHERE session_id = ? AND step_id = ?",
                (session_id, step_id))

    def remaining_steps(self) -> list[sqlite3.Row]:
        """Oldest first, without plans nobody touched for a while."""
        return self.connection.execute(
            "SELECT * FROM claude_steps WHERE NOT done AND created_at > ? "
            "ORDER BY created_at, rowid", (int(time.time()) - STEP_SECONDS,)).fetchall()

    def progress(self) -> dict[str, tuple[int, int]]:
        """Done and planned steps of each session."""
        rows = self.connection.execute(
            "SELECT session_id, SUM(done), COUNT(*) FROM claude_steps GROUP BY session_id")
        return {session: (done, planned) for session, done, planned in rows}

    def _drop_steps(self, session_id: str) -> None:
        self.connection.execute("DELETE FROM claude_steps WHERE session_id = ?", (session_id,))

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
