import json

import pytest

from myteamstat import themes
from myteamstat.agent.claude.example import example_board
from myteamstat.handlers.basic import ROWS, main_buttons
from myteamstat.images.task_table import draw_task_table

BUILT_IN = sorted(path.stem for path in themes.BUILT_IN.glob("*.json"))


def contrast(one: str, two: str) -> float:
    """How well two colors can be told apart, from 1 to 21 (WCAG)."""
    def light(color):
        parts = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        parts = [p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4 for p in parts]
        return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]
    high, low = sorted((light(one), light(two)), reverse=True)
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize("name", BUILT_IN)
def test_built_in_theme_is_complete_and_readable(name):
    data = json.loads((themes.BUILT_IN / f"{name}.json").read_text(encoding="utf-8"))
    base = themes.load_theme()
    for part in ("colors", "buttons", "icons"):
        assert data[part].keys() == getattr(base, part).keys()
    colors = themes.load_theme(name).colors
    for key in ("text", "muted", "running", "remaining", "done", "failed"):
        assert contrast(colors[key], colors["card"]) >= 4.5, key
    assert draw_task_table(example_board(), themes.load_theme(name)).startswith(b"\x89PNG")


def test_every_main_button_has_a_look():
    keys = [key for row in main_buttons(themes.load_theme()).keyboard for key in row]
    assert len(keys) == sum(len(row) for row in ROWS)


def test_own_theme_may_be_partial_and_broken_ones_are_skipped(monkeypatch, tmp_path):
    monkeypatch.setattr(themes, "OWN", tmp_path)
    (tmp_path / "mine.json").write_text('{"colors": {"text": "#ffffff"}}')
    (tmp_path / "broken.json").write_text("{")
    (tmp_path / "badcolor.json").write_text('{"colors": {"text": "white"}}')
    (tmp_path / "badstyle.json").write_text('{"buttons": {"tasks": {"icon": "x", "style": "pink"}}}')
    (tmp_path / "list.json").write_text("[]")
    found = themes.all_themes()
    assert sorted(found.keys() - set(BUILT_IN)) == ["mine"]
    assert found["mine"].colors["text"] == "#ffffff"
    assert found["mine"].icons == themes.load_theme().icons


def test_unknown_theme_falls_back_to_the_default():
    assert themes.load_theme("gone").name == themes.DEFAULT


def test_choosing_a_theme_changes_pictures_and_buttons(bot):
    assert [call[0] for call in bot.send("🎨 Theme")] == ["sendPhoto"]
    calls = bot.press("theme:forest")
    assert [call[0] for call in calls] == ["editMessageMedia", "sendMessage"]
    assert calls[1][1]["reply_markup"].keyboard[0][0].text == "🌿 Tasks"
    assert bot.send("🌿 Tasks")[0][0] == "sendPhoto"
    assert bot.send("📋 Tasks")[0][0] == "sendPhoto"  # an old button still works
    assert bot.press("theme:forest") == []
    assert bot.press("theme:../../etc") == []
