"""Checks a built program: python packaging/smoke_test.py dist/myteamstat

Installs and removes the real background service on Windows and macOS.
"""
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

program = Path(sys.argv[1]).absolute()
if program.is_dir():
    program /= "myteamstat.exe" if os.name == "nt" else "myteamstat"
home = Path(tempfile.mkdtemp())
environment = {**os.environ, "MYTEAMSTAT_HOME": str(home), "PYTHONUTF8": "1"}


def run(*arguments: str, **options) -> str:
    print("$ myteamstat", *arguments, flush=True)
    result = subprocess.run([str(program), *arguments], env=environment, timeout=120,
                            capture_output=True, **options)
    output = (result.stdout + result.stderr).decode(errors="replace").strip()
    print(output, flush=True)
    assert result.returncode == 0, f"exit code {result.returncode}"
    return output


run("--version")
run("init", "--http-api", "123:INVALID", "--owner-id", "1")
assert "HTTP_API=123:INVALID\n" in (home / ".env").read_text()
event = {"hook_event_name": "UserPromptSubmit", "session_id": "s", "cwd": "/x/demo"}
run("hook", input=json.dumps(event).encode())
database = sqlite3.connect(home / "myteamstat.db")
assert database.execute("SELECT project FROM claude_tasks").fetchall() == [("demo",)]
database.close()

run("preview", str(home / "pictures"))
assert (home / "pictures" / "midnight.png").stat().st_size > 10_000

if sys.platform in ("win32", "darwin"):
    # Telegram rejects this token. That message in the log proves the service ran.
    log = home / "myteamstat.log"
    run("service", "install")
    try:
        end = time.time() + 60
        while time.time() < end and not (log.exists() and "InvalidToken" in log.read_text()):
            time.sleep(1)
        if os.name == "nt" and not log.exists():
            print(subprocess.run(["schtasks", "/Query", "/V", "/FO", "LIST", "/TN", "myteamstat"],
                                 capture_output=True, text=True).stdout)
        assert log.exists(), "the service did not start"
        assert "InvalidToken" in log.read_text(), log.read_text()
        run("service", "restart")
        run("service", "status")
    finally:
        run("service", "uninstall")
print("All checks passed.")
