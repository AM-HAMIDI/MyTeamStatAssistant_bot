import pytest

from myteamstat.agent.claude import recorder
from myteamstat.config import Settings, read_levels


@pytest.fixture
def use(claude):
    def report(percent, resets_at=1_003_900, window="five_hour"):
        recorder.record_status({"rate_limits": {
            window: {"used_percentage": percent, "resets_at": resets_at}}}, claude.store)
        claude.check()
    return report


def test_each_level_warns_once(claude, use):
    use(79.9)
    assert claude.messages == []
    use(81)
    use(85)
    assert claude.messages == ["⚠️ You used 81% of your 5-hour Claude limit. It resets in 1h 5m."]
    use(96)
    use(99)
    assert len(claude.messages) == 2


def test_a_jump_over_two_levels_warns_once(claude, use):
    use(97)
    use(98)
    assert len(claude.messages) == 1


def test_a_new_window_warns_again(claude, use):
    use(90)
    claude.clock.value = 1_004_000
    claude.check()  # announces the reset
    use(90, resets_at=1_022_000)
    assert [text.split()[0] for text in claude.messages] == ["⚠️", "♻️", "⚠️"]


def test_no_warning_after_the_window_ended(claude, use):
    recorder.record_status({"rate_limits": {
        "five_hour": {"used_percentage": 90, "resets_at": 1_003_900}}}, claude.store)
    claude.clock.value = 1_004_000
    claude.check()
    assert len(claude.messages) == 1 and "reset" in claude.messages[0]


def test_warnings_can_be_turned_off(claude, use):
    claude.context.bot_data["settings"] = Settings(token="x", owner_id=1, claude_warn_percent=())
    use(99)
    assert claude.messages == []


def test_levels_setting():
    assert read_levels("80, 95") == (80, 95)
    assert read_levels("") == read_levels("0") == ()
    with pytest.raises(SystemExit):
        read_levels("high")
