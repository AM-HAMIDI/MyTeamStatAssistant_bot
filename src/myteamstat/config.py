"""Settings read from the .env file in the project root."""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


@dataclass(frozen=True)
class Settings:
    token: str
    proxy_url: str | None


def load_settings() -> Settings:
    load_dotenv(ENV_FILE)
    token = os.getenv("HTTP_API")
    if not token:
        raise SystemExit("Set HTTP_API in the .env file first.")
    return Settings(token=token, proxy_url=os.getenv("PROXY_URL") or None)
