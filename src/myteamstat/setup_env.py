"""Creates and changes the .env file: from questions, arguments or a finished file."""
import getpass
import os
import re
import shutil
import sys
from pathlib import Path

from myteamstat import paths

# Setting, question, and whether the answer stays hidden while typing
QUESTIONS = [
    ("HTTP_API", "Bot token from @BotFather", True),
    ("OWNER_ID", "Your Telegram user id (empty: the log shows it when you message the bot)", False),
    ("GITHUB_PAT", "GitHub token, classic (empty: no GitHub)", True),
    ("PROXY_URL", "Proxy address (empty: none)", False),
    ("POLL_MINUTES", "Minutes between GitHub checks (empty: 5)", False),
]
NUMBERS = ("OWNER_ID", "POLL_MINUTES")


def check(name: str, value: str) -> str:
    """Return what is wrong with a value, or nothing."""
    if name in NUMBERS and value and not re.fullmatch(r"[0-9]+", value):
        return f"{name} must be a number."
    if name == "HTTP_API" and not re.fullmatch(r"\d+:[\w-]+", value):
        return "HTTP_API must look like 123456:ABC-def."
    if re.search(r"[\s\"'#$\\]", value):
        return f"{name} must not contain spaces, quotes, #, $ or backslashes."
    return ""


def ask() -> dict[str, str]:
    print("Press Enter to skip a question. Tokens stay invisible while you type.\n")
    values = {}
    for name, question, secret in QUESTIONS:
        while True:
            value = (getpass.getpass if secret else input)(f"{question}: ").strip()
            wrong = check(name, value)
            if not wrong:
                break
            print(wrong)
        if value:
            values[name] = value
    return values


def _save(text: str) -> None:
    """Write .env so that only you can read it, from the first moment."""
    temporary = paths.ENV_FILE.with_name(".env.new")
    temporary.unlink(missing_ok=True)
    with os.fdopen(os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600),
                   "w", encoding="utf-8") as file:
        file.write(text)
    os.replace(temporary, paths.ENV_FILE)


def write(values: dict[str, str]) -> None:
    """Set these values and keep every other line."""
    for name, value in values.items():
        wrong = check(name, value)
        if wrong:
            raise SystemExit(wrong)
    source = paths.ENV_FILE if paths.ENV_FILE.exists() else paths.PACKAGE / "env.example"
    text = source.read_text(encoding="utf-8")
    for name, value in values.items():
        line = f"{name}={value}"
        text, found = re.subn(rf"(?m)^{name}=.*$", lambda _: line, text)
        if not found:
            text = f"{text.rstrip()}\n{line}\n"
    _save(text)


def init(env_file: str | None, values: dict[str, str]) -> None:
    paths.HOME.mkdir(parents=True, exist_ok=True)
    existed = paths.ENV_FILE.exists()
    if env_file:
        if existed:
            raise SystemExit(f"{paths.ENV_FILE} already exists. Delete it first to replace it.")
        _save(Path(env_file).expanduser().read_text(encoding="utf-8-sig"))
    if values:
        write(values)
    elif not env_file and not existed:
        write(ask() if sys.stdin and sys.stdin.isatty() else {})
    print(f"Settings: {paths.ENV_FILE}\nNext: myteamstat service install")
