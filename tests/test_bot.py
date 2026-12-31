from myteamstat.bot import build_app
from myteamstat.config import Settings


def test_app_has_lock_and_handlers():
    app = build_app(Settings(token="123:TEST", owner_id=1))
    assert len(app.handlers[-1]) == 1  # owner lock
    assert len(app.handlers[0]) == 7
