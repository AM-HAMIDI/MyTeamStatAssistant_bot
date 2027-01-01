"""Settings read from the .env file."""
import os
from dataclasses import dataclass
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
    db_path: Path = DB_FILE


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
    )
