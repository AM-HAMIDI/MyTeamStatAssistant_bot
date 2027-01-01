from myteamstat.bot import build_app
from myteamstat.config import Settings


def test_app_has_lock_handlers_and_timer(tmp_path):
    settings = Settings(token="123:TEST", owner_id=1, github_token="abc",
                        db_path=tmp_path / "test.db")
    app = build_app(settings)
    assert len(app.handlers[-1]) == 1  # owner lock
    assert len(app.handlers[0]) == 14
    assert len(app.job_queue.jobs()) == 2  # GitHub and Claude
