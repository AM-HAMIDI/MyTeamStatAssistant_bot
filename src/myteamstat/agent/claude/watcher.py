"""Sends Claude Code alerts: finished tasks, usage warnings and resets, waiting prompts."""
import time

from telegram.ext import Application, ContextTypes

from myteamstat.agent.claude.messages import reset_text, task_text, warning_text
from myteamstat.agent.claude.process import is_alive
from myteamstat.themes import current_theme

CHECK_SECONDS = 10
# Alerts older than this are dropped, for example after the bot was off
STALE_SECONDS = 3600


def fail_dead_tasks(store) -> None:
    """A crash or power cut ends Claude Code without any report."""
    for task in store.running():
        if task["process"] and not is_alive(task["process"]):
            store.fail_session(task["session_id"], "Claude Code stopped unexpectedly")


async def check_claude(context: ContextTypes.DEFAULT_TYPE) -> None:
    settings, store = context.bot_data["settings"], context.bot_data["claude_store"]
    icons = current_theme(context.bot_data).icons

    async def send(text: str) -> None:
        await context.bot.send_message(settings.owner_id, text)

    # Everything is marked only after sending, so a failed message is retried next time
    for row in store.due_resets():
        await send(reset_text(row["window"], icons))
        store.mark_reset_sent(row)

    for row, level in store.due_warnings(settings.claude_warn_percent):
        await send(warning_text(row, icons))
        store.mark_warned(row, level)

    fail_dead_tasks(store)
    for task in store.unannounced():
        fresh = time.time() - task["finished_at"] <= STALE_SECONDS
        long_enough = task["finished_at"] - task["started_at"] >= settings.claude_min_seconds
        if fresh and long_enough:
            await send(task_text(task, settings.claude_show_titles, icons))
        store.mark_announced(task["id"])

    for event in store.events():
        if event["kind"] == "reset":
            await send(reset_text(event["detail"], icons))
        elif event["kind"] == "waiting" and time.time() - event["created_at"] <= STALE_SECONDS:
            await send(f"{icons['waiting']} Claude is waiting for you in {event['project']}.")
        store.delete_event(event["id"])


def register(app: Application) -> None:
    if app.bot_data["settings"].owner_id:
        app.job_queue.run_repeating(check_claude, interval=CHECK_SECONDS, first=5)
