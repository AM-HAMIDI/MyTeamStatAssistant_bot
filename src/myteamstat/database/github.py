"""Remembers which GitHub alerts were already sent."""
from myteamstat.database.database import Store


class NotificationStore(Store):
    SCHEMA = """
    CREATE TABLE IF NOT EXISTS sent (
        thread_id TEXT, updated_at TEXT, PRIMARY KEY (thread_id, updated_at));
    """

    def unseen(self, items: list[dict]) -> list[dict]:
        query = "SELECT 1 FROM sent WHERE thread_id = ? AND updated_at = ?"
        return [item for item in items
                if not self.connection.execute(query, (item["id"], item["updated_at"])).fetchone()]

    def mark_sent(self, items: list[dict]) -> None:
        with self.connection:
            self.connection.executemany(
                "INSERT OR IGNORE INTO sent VALUES (?, ?)",
                [(item["id"], item["updated_at"]) for item in items])
