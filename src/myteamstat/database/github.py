"""Remembers which GitHub alerts were already sent."""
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
