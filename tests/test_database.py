import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor

from myteamstat.database import database
from myteamstat.database.github import KEEP_SECONDS, NotificationStore

ITEM = {"id": "1", "updated_at": "2027-01-01T10:00:00Z"}
LATEST = len(list(database.MIGRATIONS.glob("*.sql")))


def test_old_database_is_upgraded_without_losing_data(tmp_path):
    path = tmp_path / "old.db"
    old = sqlite3.connect(path)
    with old:
        old.execute("CREATE TABLE sent (thread_id TEXT, updated_at TEXT, "
                    "PRIMARY KEY (thread_id, updated_at))")
        old.execute("INSERT INTO sent VALUES ('1', '2027-01-01T10:00:00Z')")
    old.close()
    store = NotificationStore(path)
    assert store.unseen([ITEM]) == []
    store.clean()
    assert store.unseen([ITEM]) == []
    assert store.connection.execute("PRAGMA user_version").fetchone()[0] == LATEST


def test_programs_starting_together_migrate_once(tmp_path):
    def open_and_close(_):
        connection = database.connect(tmp_path / "new.db")
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        connection.close()
        return version

    with ThreadPoolExecutor(8) as pool:
        assert set(pool.map(open_and_close, range(8))) == {LATEST}


def test_old_alerts_are_removed_but_current_ones_are_kept(monkeypatch):
    now = time.time()
    store = NotificationStore(":memory:")
    store.mark_sent([ITEM, {**ITEM, "id": "gone"}])
    monkeypatch.setattr(time, "time", lambda: now + KEEP_SECONDS + 60)
    store.mark_sent([ITEM])  # still listed by GitHub
    store.clean()
    assert store.unseen([ITEM]) == []
    assert len(store.unseen([{**ITEM, "id": "gone"}])) == 1
