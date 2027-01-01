"""Settings read from the .env file."""
import os
from dataclasses import dataclass
from datetime import time
from pathlib import Path

from dotenv import load_dotenv

from myteamstat.paths import DB_FILE, ENV_FILE


@dataclass(frozen=True)
class Settings:
    token: str
    proxy_url: str | None = None
    owner_id: int | None = None
    github_token: str | None = None
    poll_minutes: int = 5
    claude_min_seconds: int = 0
    claude_show_titles: bool = False
    claude_warn_percent: tuple[int, ...] = (80, 95)
    summary_time: time | None = None
    db_path: Path = DB_FILE


def read_levels(text: str) -> tuple[int, ...]:
    """Turn "80, 95" into numbers. Empty or 0 means no warnings."""
    try:
        levels = tuple(int(part) for part in text.split(",") if part.strip())
    except ValueError:
        raise SystemExit(f"CLAUDE_WARN_PERCENT must look like 80,95 and not {text!r}") from None
    return tuple(level for level in levels if level > 0)


def read_time(text: str) -> time | None:
    if not text.strip():
        return None
    try:
        return time.fromisoformat(text.strip())
    except ValueError:
        raise SystemExit(f"SUMMARY_TIME must look like 21:00 and not {text!r}") from None


def load_settings() -> Settings:
    load_dotenv(ENV_FILE)
    token = os.getenv("HTTP_API")
    if not token:
        raise SystemExit(f"Set HTTP_API in {ENV_FILE} first. To create that file: myteamstat init")
    owner = os.getenv("OWNER_ID")
    return Settings(
        token=token,
        proxy_url=os.getenv("PROXY_URL") or None,
        owner_id=int(owner) if owner else None,
        github_token=os.getenv("GITHUB_PAT") or None,
        poll_minutes=max(1, int(os.getenv("POLL_MINUTES") or 5)),
        claude_min_seconds=int(os.getenv("CLAUDE_MIN_SECONDS") or 0),
        claude_show_titles=os.getenv("CLAUDE_SHOW_TITLES") == "1",
        claude_warn_percent=read_levels(os.getenv("CLAUDE_WARN_PERCENT", "80,95")),
        summary_time=read_time(os.getenv("SUMMARY_TIME", "")),
    )
