from myteamstat.bot import build_app


def test_handlers_are_registered():
    app = build_app("123:TEST")
    assert len(app.handlers[0]) == 5
