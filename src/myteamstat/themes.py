"""Themes: the colors of the images. Each one is a JSON file in assets/themes/."""
import json
from dataclasses import dataclass

from myteamstat.paths import PACKAGE

THEMES = PACKAGE / "assets" / "themes"
DEFAULT = "midnight"


@dataclass(frozen=True)
class Theme:
    name: str
    title: str
    colors: dict[str, str]


def load_theme(name: str = DEFAULT) -> Theme:
    data = json.loads((THEMES / f"{name}.json").read_text(encoding="utf-8"))
    return Theme(name, data["title"], data["colors"])
