"""Claude results: /tasks and /claude, and their buttons."""
from telegram.constants import ParseMode
from telegram.ext import Application

from myteamstat.agent.claude.board import build_board
from myteamstat.agent.claude.messages import format_board, format_usage
from myteamstat.agent.claude.watcher import fail_dead_tasks
from myteamstat.handlers.view import add_view, picture
from myteamstat.themes import current_theme


async def tasks(bot_data: dict) -> dict:
    store = bot_data["claude_store"]
    fail_dead_tasks(store)
    board = build_board(store, bot_data["settings"].claude_show_titles)
    theme = current_theme(bot_data)
    return await picture("task_table", "draw_task_table", board, theme) \
        or {"text": format_board(board, theme.icons), "parse_mode": ParseMode.HTML}


async def usage(bot_data: dict) -> dict:
    store = bot_data["claude_store"]
    fail_dead_tasks(store)
    running = sum(task["kind"] == "task" for task in store.running())
    return {"text": f"{format_usage(store.usage())}\n\nRunning tasks: {running}"}


def register(app: Application) -> None:
    add_view(app, "tasks", tasks, main_button=True)
    add_view(app, "claude", usage, main_button=True)
