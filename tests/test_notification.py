import asyncio

import httpx

from myteamstat.github.client import GitHub
from myteamstat.github.notification import fetch_unread, format_notifications, web_url

ITEM = {"repository": {"full_name": "me/app"}, "subject": {"title": "Fix bug"},
        "reason": "review_requested"}


def test_fetch_sends_token():
    def fake_github(request):
        assert request.headers["Authorization"] == "Bearer abc"
        return httpx.Response(200, json=[ITEM])

    items = asyncio.run(fetch_unread(GitHub("abc", transport=httpx.MockTransport(fake_github))))
    assert items == [ITEM]


def test_format_notification():
    assert "me/app: Fix bug (review requested)" in format_notifications([ITEM])


def test_format_empty():
    assert format_notifications([]) == "No unread GitHub notifications."


def test_web_url_opens_in_browser():
    url = "https://api.github.com/repos/me/app/pulls/7"
    item = {**ITEM, "subject": {"title": "Fix", "url": url}}
    assert web_url(item) == "https://github.com/me/app/pull/7"
    ci = {**ITEM, "subject": {"title": "CI", "url": None, "type": "CheckSuite"}}
    assert web_url(ci) == "https://github.com/me/app/actions"
