"""The myteamstat command.

Imports stay inside the functions: Claude Code runs `hook` on every event,
so it must not load the Telegram library. --home must be known before paths.py loads.
"""
import argparse
import os
import shutil

from myteamstat import __version__


def init() -> None:
    """Create the settings file if it does not exist."""
    from myteamstat import paths
    if paths.ENV_FILE.exists():
        print(f"Settings: {paths.ENV_FILE}")
        return
    paths.HOME.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(paths.PACKAGE / "env.example", paths.ENV_FILE)
    os.chmod(paths.ENV_FILE, 0o600)  # it will hold your tokens
    print(f"Created {paths.ENV_FILE}\nFill it in, then run: myteamstat service install")


def run(log_file: bool) -> None:
    from myteamstat.bot import main as run_bot
    run_bot(log_file)


def service(action: str) -> None:
    from myteamstat.service import manager
    if action == "install":
        from myteamstat.config import load_settings
        load_settings()  # stops here with a clear message when settings are missing
        from myteamstat.paths import ENV_FILE
        if ENV_FILE.exists():
            os.chmod(ENV_FILE, 0o600)
    print(getattr(manager.current(), action)())


def claude(action: str) -> None:
    from myteamstat.agent.claude import setup
    setup.update(remove=action == "disconnect")


def main(arguments: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="myteamstat", description="Developer assistant for Telegram")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--home", help="folder with .env and the database")
    commands = parser.add_subparsers(dest="command")
    runner = commands.add_parser("run", help="run the bot in this window (default)")
    runner.add_argument("--log-file", action="store_true", help="write logs to a file")
    commands.add_parser("init", help="create the settings file")
    commands.add_parser("service", help="start the bot with this device").add_argument(
        "action", choices=["install", "uninstall", "restart", "status"])
    commands.add_parser("claude", help="connect Claude Code on this device").add_argument(
        "action", choices=["connect", "disconnect"])
    commands.add_parser("hook", help="used by Claude Code").add_argument(
        "kind", nargs="?", choices=["status"])
    options = parser.parse_args(arguments)
    if options.home:
        os.environ["MYTEAMSTAT_HOME"] = options.home

    if options.command == "init":
        init()
    elif options.command == "service":
        service(options.action)
    elif options.command == "claude":
        claude(options.action)
    elif options.command == "hook":
        from myteamstat.agent.claude.recorder import record
        record(status_line=options.kind == "status")
    else:
        run(getattr(options, "log_file", False))
