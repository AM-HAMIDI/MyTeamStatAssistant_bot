"""Choices made in Telegram. Settings with secrets stay in .env."""
from myteamstat.database.database import Store


class SettingsStore(Store):
    def get(self, name: str, default: str = "") -> str:
        row = self.connection.execute(
            "SELECT value FROM settings WHERE name = ?", (name,)).fetchone()
        return row["value"] if row else default

    def set(self, name: str, value: str) -> None:
        with self.connection:
            self.connection.execute("INSERT OR REPLACE INTO settings VALUES (?, ?)", (name, value))
