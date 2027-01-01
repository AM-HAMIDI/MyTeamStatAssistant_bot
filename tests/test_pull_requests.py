"""Comment, approve and merge, against an imitation of GitHub."""
import json
import re
from types import SimpleNamespace

import httpx
import pytest

from myteamstat.github import pull_request
from myteamstat.github.client import GitHub
from myteamstat.handlers import pull_request as handler

SHA = "a1b2c3d4e5f6a7b8c9d0a1b2c3d4e5f6a7b8c9d0"
PATH = "/repos/me/app/pulls/7"


@pytest.fixture
def github(bot, monkeypatch):
    fake = SimpleNamespace(
        pr={"title": "Add <login>", "user": {"login": "sam"}, "state": "open", "merged": False,
            "draft": False, "html_url": "https://github.com/me/app/pull/7", "mergeable": True,
            "mergeable_state": "clean", "commits": 1, "changed_files": 2, "additions": 5,
            "deletions": 1, "head": {"label": "sam:login", "ref": "login", "sha": SHA},
            "base": {"ref": "main"}},
        repo={"permissions": {"push": True}, "allow_merge_commit": False,
              "allow_squash_merge": True},
        reviews=[], runs=[], files=[], base_files=[], writes=[], answer=None)

    def respond(request):
        path = request.url.path
        if request.method != "GET":
            fake.writes.append((request.method, path, json.loads(request.content)))
            if fake.answer:
                return fake.answer(request)
            return httpx.Response(200, json={"html_url": "https://github.com/me/app/pull/7#c1"})
        data = {
            "/user": {"login": "me"}, "/repos/me/app": fake.repo, PATH: fake.pr,
            f"{PATH}/reviews": fake.reviews, f"{PATH}/files": fake.files,
            f"/repos/me/app/commits/{SHA}/check-runs": {"check_runs": fake.runs},
            f"/repos/me/app/commits/{SHA}/status": {"statuses": []},
            f"/repos/me/app/compare/{SHA}...main": {"files": fake.base_files}}
        return httpx.Response(200, json=data[path]) if path in data else httpx.Response(404, json={})

    monkeypatch.setattr(pull_request, "MERGE_CHECK_SECONDS", 0)
    monkeypatch.setattr(handler, "github_of",
                        lambda data: GitHub("abc", transport=httpx.MockTransport(respond)))
    fake.id = bot.app.bot_data["store"].pr_id("me/app", 7)

    def press(data):
        calls = bot.press(data)
        assert len(calls) == 1
        keys = calls[0][1]["reply_markup"].inline_keyboard
        fake.text = calls[0][1]["text"]
        fake.keys = {re.sub(r"^\W+", "", key.text): key.callback_data for row in keys for key in row}
        return fake.text

    fake.press = press
    fake.open = lambda: press(f"pr:show:{fake.id}")
    return fake


def test_details(github):
    github.reviews = [{"user": {"login": "ann"}, "state": "CHANGES_REQUESTED"},
                      {"user": {"login": "ann"}, "state": "APPROVED"},
                      {"user": {"login": "bob"}, "state": "COMMENTED"}]
    github.runs = [{"name": "lint", "conclusion": "failure"}, {"name": "test", "conclusion": None}]
    text = github.open()
    for part in ("Add &lt;login&gt;", "sam:login → main", "1 commit, 2 files, +5 −1",
                 "Approved by ann", "Failed checks: lint", "1 check still running"):
        assert part in text
    assert "Changes requested" not in text
    assert list(github.keys) == ["Comment", "Approve", "Merge", "Open on GitHub", "Refresh"]


def test_merge_asks_first_and_names_the_commit(github):
    github.open()
    assert "Merge me/app #7 into main?" in github.press(github.keys["Merge"])
    assert github.writes == []
    assert "Merged me/app #7" in github.press(github.keys["Yes, merge"])
    assert github.writes == [("PUT", f"{PATH}/merge", {"sha": SHA, "merge_method": "squash"})]


def test_approve_asks_first_and_names_the_commit(github):
    github.open()
    github.press(github.keys["Approve"])
    assert github.writes == []
    github.press(github.keys["Yes, approve"])
    assert github.writes == [("POST", f"{PATH}/reviews", {"event": "APPROVE", "commit_id": SHA})]


@pytest.mark.parametrize("action", ["approve", "merge"])
def test_nothing_happens_after_new_commits(github, action):
    github.open()
    github.press(github.keys[action.capitalize()])
    github.pr["head"]["sha"] = "f" * 40
    assert "New commits arrived" in github.press(github.keys[f"Yes, {action}"])
    assert github.writes == []


def test_merge_warns_about_failed_checks(github):
    github.runs = [{"name": "lint", "conclusion": "failure"}]
    github.open()
    assert "Failed checks: 1" in github.press(github.keys["Merge"])


def test_conflict_is_explained_and_cannot_be_merged(github):
    github.pr.update(mergeable=False, mergeable_state="dirty")
    github.files = [{"filename": "a.py"}, {"filename": "b.py"}]
    github.base_files = [{"filename": "b.py"}, {"filename": "c.py"}]
    text = github.open()
    assert "Merge conflict" in text and "code editor" in text and "gh pr checkout 7" in text
    assert "• b.py" in text and "a.py" not in text
    assert "Merge" not in github.keys
    github.press(f"pr:merge!:{github.id}:{SHA[:12]}")  # an old button
    assert github.writes == []


@pytest.mark.parametrize("change, reason", [
    ({"mergeable": None}, "still checking"), ({"draft": True}, "draft"),
    ({"mergeable_state": "blocked"}, "rules of this branch"),
    ({"mergeable_state": "behind"}, "updated from main"),
    ({"state": "closed", "merged": True}, "(merged)")])
def test_no_merge_button_when_merging_is_impossible(github, change, reason):
    github.pr.update(change)
    assert reason in github.open()
    assert "Merge" not in github.keys


def test_no_merge_button_without_write_access(github):
    github.repo["permissions"] = {"push": False}
    github.open()
    assert "Merge" not in github.keys


def test_own_pull_request_cannot_be_approved(github):
    github.pr["user"]["login"] = "me"
    github.open()
    assert "Approve" not in github.keys and "Merge" in github.keys


def test_refusal_of_github_is_shown(github):
    github.answer = lambda request: httpx.Response(403, json={"message": "No access"})
    github.open()
    github.press(github.keys["Merge"])
    text = github.press(github.keys["Yes, merge"])
    assert "Not done" in text and "No access" in text and "scope" in text


def test_lost_answer_is_not_called_a_failure(github):
    def lost(request):
        raise httpx.ReadTimeout("")
    github.answer = lost
    github.open()
    github.press(github.keys["Merge"])
    assert "may or may not have worked" in github.press(github.keys["Yes, merge"])
    assert len(github.writes) == 1


def test_comment_is_posted_from_a_reply(github, bot):
    github.open()
    question = bot.press(github.keys["Comment"])[0][1]["text"]
    assert github.writes == []
    answer = bot.send("Tasks", answer_to=question)  # also the name of a main button
    assert "Posted on me/app #7" in answer[0][1]["text"]
    assert github.writes == [("POST", "/repos/me/app/issues/7/comments", {"body": "Tasks"})]


def test_ordinary_reply_is_not_posted(github, bot):
    bot.send("hello", answer_to="Hi Sam! Choose a button below.")
    assert github.writes == []


def test_unknown_number_does_nothing(github, bot):
    assert bot.press("pr:merge!:999:abc") == []
    assert github.writes == []
