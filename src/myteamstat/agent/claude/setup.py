"""Connects Claude Code to the bot by editing ~/.claude/settings.json.

Existing hooks are kept and a backup is saved.
"""
import json
import os
import re
import shlex
import shutil
import time
from pathlib import Path

from myteamstat.paths import program

SETTINGS = Path.home() / ".claude" / "settings.json"
# Forward slashes work in every shell Claude Code uses, also on Windows
COMMAND = shlex.join([program()[0].replace("\\", "/"), *program()[1:], "hook"])
# Also matches the command used before version 0.8
OURS = re.compile(r"myteamstat(\.exe)?'? hook|myteamstat\.agent\.claude\.recorder")
EVENTS = ("UserPromptSubmit", "Stop", "StopFailure", "SubagentStart", "SubagentStop",
          "SessionEnd", "Notification", "Interrupt", "TaskCreated", "TaskCompleted")


def disconnect(settings: dict) -> dict:
    result = json.loads(json.dumps(settings))
    hooks = result.get("hooks", {})
    for event in EVENTS:
        if event not in hooks:
            continue
        groups = []
        for group in hooks[event]:
            kept = [h for h in group.get("hooks", []) if not OURS.search(h.get("command", ""))]
            if kept:
                groups.append({**group, "hooks": kept})
        if groups:
            hooks[event] = groups
        else:
            del hooks[event]
    if "hooks" in result and not hooks:
        del result["hooks"]
    if OURS.search((result.get("statusLine") or {}).get("command", "")):
        del result["statusLine"]
    return result


def connect(settings: dict) -> dict:
    result = disconnect(settings)
    if result.get("statusLine"):
        raise SystemExit("You already have a Claude Code status line. Nothing was changed.\n"
                         "Remove it first; usage reset alerts need that place.")
    for event in EVENTS:
        result.setdefault("hooks", {}).setdefault(event, []).append(
            {"hooks": [{"type": "command", "command": COMMAND, "timeout": 10}]})
    result["statusLine"] = {"type": "command", "command": f"{COMMAND} status"}
    return result


def update(remove: bool) -> None:
    path = SETTINGS.resolve()
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    new = disconnect(old) if remove else connect(old)
    if new == old:
        print("Nothing to change.")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if path.exists():
        backup = path.with_name(f"{path.name}.{int(time.time())}.bak")
        shutil.copy2(path, backup)
        shutil.copymode(path, temporary)
        print(f"Backup: {backup}")
    os.replace(temporary, path)
    print("Claude Code disconnected." if remove else
          "Claude Code connected. Restart open sessions to apply it.")
