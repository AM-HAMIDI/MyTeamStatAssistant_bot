"""Buttons below a pull request: comment, approve and merge.

Approve and merge always ask first, and only act on the exact commit you were shown.
"""
import re

import httpx
from telegram import ForceReply, InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from myteamstat.github import pull_request
from myteamstat.github.client import problem
from myteamstat.handlers.view import github_of, replace

PROMPT = "💬 Comment on {repo} #{number}\nReply to this message with your comment. It will be posted on GitHub."
PROMPT_PATTERN = re.compile(r"^💬 Comment on (\S+/\S+) #(\d+)\n")
SHA_LENGTH = 12
UNSURE = ("The connection broke before GitHub answered, so this may or may not have worked. "
          "Check before you try again.")


def pr_buttons(store, prs: list[dict]) -> list[list[InlineKeyboardButton]]:
    """One button per pull request, which opens its details."""
    return [[InlineKeyboardButton(f"{pr['repo'].split('/')[1][:30]} #{pr['number']}",
                                  callback_data=f"pr:show:{store.pr_id(pr['repo'], pr['number'])}")]
            for pr in prs]


def _actions(pr: pull_request.PullRequest, pr_id: int) -> InlineKeyboardMarkup:
    def key(text: str, action: str, style: str | None = None) -> InlineKeyboardButton:
        return InlineKeyboardButton(text, callback_data=f"pr:{action}:{pr_id}:{pr.sha[:SHA_LENGTH]}",
                                    style=style)

    first = [key("💬 Comment", "comment")]
    if pr.state in ("open", "draft") and not pr.mine:  # GitHub refuses approving your own
        first.append(key("✅ Approve", "approve"))
    if not pr.merge_problem:
        first.append(key("🔀 Merge", "merge", "primary"))
    return InlineKeyboardMarkup([first, [InlineKeyboardButton("🔗 Open on GitHub", url=pr.url),
                                         key("🔄 Refresh", "show")]])


def _question(pr: pull_request.PullRequest, action: str, pr_id: int) -> tuple[str, InlineKeyboardMarkup]:
    if action == "merge":
        text = f"Merge {pr.name} into {pr.base}?\n{pr.title[:200]}\n{pr.size}\nMethod: {pr.merge_method}"
        if pr.checks_failed:
            text += f"\n\n⚠️ Failed checks: {len(pr.checks_failed)}"
        elif pr.checks_running:
            text += f"\n\n⚠️ Checks still running: {pr.checks_running}"
        if pr.refused_by:
            text += "\n\n⚠️ A reviewer requested changes."
    else:
        text = f"Approve {pr.name}?\n{pr.title[:200]}\n{pr.size}\n\nHave you read the code?"
    sha = pr.sha[:SHA_LENGTH]
    return text, InlineKeyboardMarkup([[
        InlineKeyboardButton(f"Yes, {action}", callback_data=f"pr:{action}!:{pr_id}:{sha}",
                             style="success"),
        InlineKeyboardButton("Cancel", callback_data=f"pr:show:{pr_id}")]])


async def press(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    _, action, pr_id, *rest = query.data.split(":")
    target = context.bot_data["store"].pr(int(pr_id))
    if not target:
        await query.answer("This pull request is no longer known. Open the list again.")
        return
    repo, number = target
    if action == "comment":
        await query.answer()
        await query.message.reply_text(
            PROMPT.format(repo=repo, number=number),
            reply_markup=ForceReply(input_field_placeholder="Your comment"))
        return

    await query.answer("Working…")
    github, retry = github_of(context.bot_data), InlineKeyboardMarkup([[
        InlineKeyboardButton("🔄 Show pull request", callback_data=f"pr:show:{pr_id}")]])
    try:
        pr = await pull_request.fetch(repo, number, github)
    except httpx.HTTPError as error:
        await replace(query, {"text": problem(error)}, retry)
        return
    if action == "show":
        await _show(query, pr, pr_id)
        return

    allowed = not pr.merge_problem if action.startswith("merge") \
        else pr.state in ("open", "draft") and not pr.mine
    if not allowed:
        await _show(query, pr, pr_id, "This is no longer possible.")
    elif not rest or not pr.sha.startswith(rest[0]):
        await _show(query, pr, pr_id, "New commits arrived since you opened this. Look again first.")
    elif not action.endswith("!"):
        text, markup = _question(pr, action, int(pr_id))
        await replace(query, {"text": text}, markup)
    else:
        await _act(query, pr, action.rstrip("!"), github, retry)


async def _show(query, pr, pr_id, notice: str = "") -> None:
    text = pull_request.describe(pr)
    if notice:
        text = f"⚠️ {notice}\n\n{text}"
    await replace(query, {"text": text, "parse_mode": ParseMode.HTML}, _actions(pr, int(pr_id)))


async def _act(query, pr, action: str, github, retry) -> None:
    try:
        await (pull_request.merge if action == "merge" else pull_request.approve)(pr, github)
        text = f"🔀 Merged {pr.name} into {pr.base}." if action == "merge" else f"✅ Approved {pr.name}."
    except httpx.HTTPStatusError as error:
        text = f"Not done. {problem(error)}"
    except httpx.ConnectError as error:  # nothing was sent
        text = f"Not done. {problem(error)}"
    except httpx.HTTPError:
        text = UNSURE
    await replace(query, {"text": text}, retry)


class _AnswersPrompt(filters.MessageFilter):
    def filter(self, message) -> bool:
        asked = message.reply_to_message
        return bool(asked and asked.from_user and asked.from_user.id == message.get_bot().id
                    and PROMPT_PATTERN.match(asked.text or ""))


async def post_comment(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    # The question names the pull request, so this also works after a restart
    repo, number = PROMPT_PATTERN.match(update.message.reply_to_message.text).groups()
    try:
        url = await pull_request.comment(repo, int(number), update.message.text,
                                         github_of(context.bot_data))
        text = f"💬 Posted on {repo} #{number}.\n{url}"
    except (httpx.HTTPStatusError, httpx.ConnectError) as error:
        text = f"Not posted. {problem(error)}"
    except httpx.HTTPError:
        text = UNSURE
    await update.message.reply_text(text)


def register(app: Application) -> None:
    app.add_handler(MessageHandler(
        filters.UpdateType.MESSAGE & filters.TEXT & _AnswersPrompt(), post_comment))
    app.add_handler(CallbackQueryHandler(
        press, pattern=r"^pr:(show|comment|approve!?|merge!?):\d+(:[0-9a-f]+)?$"))
