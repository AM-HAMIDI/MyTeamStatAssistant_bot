"""Remembers which GitHub alerts were already sent, and the pull requests behind buttons."""
import time

from myteamstat.database.database import Store

KEEP_SECONDS = 180 * 86400


class NotificationStore(Store):
    def unseen(self, items: list[dict]) -> list[dict]:
        query = "SELECT 1 FROM sent WHERE thread_id = ? AND updated_at = ?"
        return [item for item in items
                if not self.connection.execute(query, (item["id"], item["updated_at"])).fetchone()]

    def mark_sent(self, items: list[dict]) -> None:
        """Also renews items GitHub still lists, so cleaning up never repeats an alert."""
        now = int(time.time())
        with self.connection:
            self.connection.executemany(
                "INSERT OR REPLACE INTO sent (thread_id, updated_at, sent_at) VALUES (?, ?, ?)",
                [(item["id"], item["updated_at"], now) for item in items])

    def clean(self) -> None:
        with self.connection:
            self.connection.execute(
                "DELETE FROM sent WHERE sent_at < ?", (int(time.time()) - KEEP_SECONDS,))

    def pr_id(self, repo: str, number: int) -> int:
        with self.connection:
            self.connection.execute(
                "INSERT OR IGNORE INTO github_prs (repo, number) VALUES (?, ?)", (repo, number))
        return self.connection.execute(
            "SELECT id FROM github_prs WHERE repo = ? AND number = ?",
            (repo, number)).fetchone()["id"]

    def pr(self, pr_id: int) -> tuple[str, int] | None:
        row = self.connection.execute(
            "SELECT repo, number FROM github_prs WHERE id = ?", (pr_id,)).fetchone()
        return (row["repo"], row["number"]) if row else None
