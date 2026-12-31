import asyncio

import httpx

from myteamstat.github.notification import fetch_unread, format_notifications

ITEM = {"repository": {"full_name": "me/app"}, "subject": {"title": "Fix bug"},
        "reason": "review_requested"}


def test_fetch_sends_token():
    def fake_github(request):
        assert request.headers["Authorization"] == "Bearer abc"
        return httpx.Response(200, json=[ITEM])

    items = asyncio.run(fetch_unread("abc", transport=httpx.MockTransport(fake_github)))
    assert items == [ITEM]


def test_format_notification():
    assert "me/app: Fix bug (review_requested)" in format_notifications([ITEM])


def test_format_empty():
    assert format_notifications([]) == "No unread GitHub notifications."
