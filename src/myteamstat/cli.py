"""The myteamstat command.

Imports stay inside the functions: Claude Code runs `hook` on every event,
so it must not load the Telegram library. --home must be known before paths.py loads.
"""
import argparse
import os

from myteamstat import __version__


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


def preview(folder: str) -> None:
    from pathlib import Path

    from myteamstat.example import example_board, example_summary
    from myteamstat.images.summary import draw_summary
    from myteamstat.images.task_table import draw_task_table
    from myteamstat.themes import all_themes
    target = Path(folder)
    target.mkdir(parents=True, exist_ok=True)
    for name, theme in all_themes().items():
        (target / f"{name}.png").write_bytes(draw_task_table(example_board(), theme))
        (target / f"{name}-summary.png").write_bytes(draw_summary(example_summary(), theme))
        print(target / f"{name}.png")


def main(arguments: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="myteamstat", description="Developer assistant for Telegram")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--home", help="folder with .env and the database")
    commands = parser.add_subparsers(dest="command")
    runner = commands.add_parser("run", help="run the bot in this window (default)")
    runner.add_argument("--log-file", action="store_true", help="write logs to a file")
    starter = commands.add_parser(
        "init", help="create the settings file",
        description="Asks for the settings, unless you give them here. Other users of this computer "
                    "can see arguments while the command runs, so prefer --env or the questions "
                    "for tokens on a shared one.")
    starter.add_argument("--env", metavar="FILE", help="use this finished .env file")
    for name in ("HTTP_API", "OWNER_ID", "GITHUB_PAT", "PROXY_URL", "POLL_MINUTES"):
        starter.add_argument(f"--{name.lower().replace('_', '-')}", dest=name, metavar="VALUE")
    commands.add_parser("service", help="start the bot with this device").add_argument(
        "action", choices=["install", "uninstall", "restart", "status"])
    commands.add_parser("claude", help="connect Claude Code on this device").add_argument(
        "action", choices=["connect", "disconnect"])
    commands.add_parser("preview", help="draw every theme into a folder").add_argument("folder")
    commands.add_parser("hook", help="used by Claude Code").add_argument(
        "kind", nargs="?", choices=["status"])
    options = parser.parse_args(arguments)
    if options.home:
        os.environ["MYTEAMSTAT_HOME"] = options.home

    if options.command == "init":
        from myteamstat import setup_env
        setup_env.init(options.env, {name: value for name, value in vars(options).items()
                                     if name.isupper() and value is not None})
    elif options.command == "service":
        service(options.action)
    elif options.command == "claude":
        claude(options.action)
    elif options.command == "preview":
        preview(options.folder)
    elif options.command == "hook":
        from myteamstat.agent.claude.recorder import record
        record(status_line=options.kind == "status")
    else:
        run(getattr(options, "log_file", False))
