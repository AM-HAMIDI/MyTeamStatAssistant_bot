"""Themes: colors of the images, and icons and styles of buttons and alerts.

Each theme is a JSON file in assets/themes/. To add your own, copy one of them to a
folder named `themes` next to .env and change it. See assets/themes/README.md.
"""
import json
import logging
import re
from dataclasses import dataclass

from myteamstat.paths import HOME, PACKAGE

BUILT_IN = PACKAGE / "assets" / "themes"
OWN = HOME / "themes"
DEFAULT = "midnight"
STYLES = (None, "primary", "success", "danger")
log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Theme:
    name: str
    title: str
    colors: dict[str, str]
    buttons: dict[str, dict]
    icons: dict[str, str]


def _read(path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def parse_theme(name: str, data: dict) -> Theme:
    """Anything a theme leaves out comes from the default theme."""
    base = _read(BUILT_IN / f"{DEFAULT}.json")
    parts = {part: {**base[part], **data.get(part, {})} for part in ("colors", "buttons", "icons")}
    for key, color in parts["colors"].items():
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(color)):
            raise ValueError(f"color {key} must look like #1e293b")
    for key, look in parts["buttons"].items():
        if not look.get("icon") or look.get("style") not in STYLES:
            raise ValueError(f"button {key} needs an icon, and a style of primary, success or danger")
    return Theme(name, str(data.get("title") or name), **parts)


def all_themes() -> dict[str, Theme]:
    """Built-in themes and your own. A broken file is skipped, not fatal."""
    themes = {}
    for path in [*sorted(BUILT_IN.glob("*.json")), *sorted(OWN.glob("*.json"))]:
        try:
            themes[path.stem] = parse_theme(path.stem, _read(path))
        except (ValueError, TypeError, AttributeError, OSError) as error:
            log.warning("Theme %s is skipped: %s", path, error)
    return themes


def load_theme(name: str = DEFAULT) -> Theme:
    themes = all_themes()
    return themes.get(name) or themes[DEFAULT]


def current_theme(bot_data: dict) -> Theme:
    return load_theme(bot_data["settings_store"].get("theme", DEFAULT))
