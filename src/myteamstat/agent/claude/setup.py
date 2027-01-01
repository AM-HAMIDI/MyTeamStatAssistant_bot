"""Connects Claude Code to the bot by editing ~/.claude/settings.json.

Existing hooks are kept and a backup is saved. Use --remove to undo.
"""
import argparse
import json
import os
import shlex
import shutil
import sys
import time
from pathlib import Path

SETTINGS = Path.home() / ".claude" / "settings.json"
MODULE = "myteamstat.agent.claude.recorder"
COMMAND = f"{shlex.quote(sys.executable)} -m {MODULE}"
EVENTS = ("UserPromptSubmit", "Stop", "StopFailure", "SubagentStart", "SubagentStop",
          "SessionEnd", "Notification")


def disconnect(settings: dict) -> dict:
    result = json.loads(json.dumps(settings))
    hooks = result.get("hooks", {})
    for event in EVENTS:
        if event not in hooks:
            continue
        groups = []
        for group in hooks[event]:
            kept = [h for h in group.get("hooks", []) if MODULE not in h.get("command", "")]
            if kept:
                groups.append({**group, "hooks": kept})
        if groups:
            hooks[event] = groups
        else:
            del hooks[event]
    if "hooks" in result and not hooks:
        del result["hooks"]
    if MODULE in (result.get("statusLine") or {}).get("command", ""):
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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--remove", action="store_true", help="disconnect Claude Code")
    remove = parser.parse_args().remove
    path = SETTINGS.resolve()
    old = json.loads(path.read_text()) if path.exists() else {}
    new = disconnect(old) if remove else connect(old)
    if new == old:
        print("Nothing to change.")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n")
    if path.exists():
        backup = path.with_name(f"{path.name}.{int(time.time())}.bak")
        shutil.copy2(path, backup)
        shutil.copymode(path, temporary)
        print(f"Backup: {backup}")
    os.replace(temporary, path)
    print("Claude Code disconnected." if remove else
          "Claude Code connected. Restart open sessions to apply it.")


if __name__ == "__main__":
    main()
