"""Where settings, database and logs live, and how to start this program.

Standard library only: Claude Code hooks import this file on every event.
"""
import os
import sys
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent
FROZEN = bool(getattr(sys, "frozen", False))  # running as a built executable


def home() -> Path:
    """MYTEAMSTAT_HOME, else the source folder, else ~/.myteamstat."""
    if os.getenv("MYTEAMSTAT_HOME"):
        return Path(os.environ["MYTEAMSTAT_HOME"]).expanduser().resolve()
    source = PACKAGE.parents[1]
    if not FROZEN and (source / "pyproject.toml").exists():
        return source
    return Path.home() / ".myteamstat"


def program() -> list[str]:
    """The command that starts this program on this device."""
    return [sys.executable] if FROZEN else [sys.executable, "-m", "myteamstat"]


HOME = home()
ENV_FILE = HOME / ".env"
DB_FILE = HOME / "myteamstat.db"
LOG_FILE = HOME / "myteamstat.log"
