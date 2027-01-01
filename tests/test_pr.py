import asyncio

import httpx

from myteamstat.github.client import GitHub
from myteamstat.github.pr import add_branches, fetch_incoming, format_prs


def fake_github(request):
    if request.url.path == "/user":
        return httpx.Response(200, json={"login": "me"})
    if request.url.path == "/search/issues":
        assert request.url.params["q"] == "is:pr is:open user:me -author:me"
        return httpx.Response(200, json={"items": [{
            "html_url": "https://github.com/me/app/pull/7", "created_at": "2027-01-01T10:00:00Z",
            "updated_at": "2027-01-01T10:00:00Z",
            "repository_url": "https://api.github.com/repos/me/app", "number": 7,
            "title": "Add login", "user": {"login": "sam"}}]})
    assert request.url.path == "/repos/me/app/pulls/7"
    return httpx.Response(200, json={"head": {"label": "sam:login", "ref": "login"},
                                     "base": {"ref": "main"}})


def test_incoming_pull_request():
    github = GitHub("abc", transport=httpx.MockTransport(fake_github))
    prs = asyncio.run(fetch_incoming(github))
    text = format_prs([asyncio.run(add_branches(prs[0], github))])
    assert "me/app #7: Add login (by sam)" in text
    assert "sam:login → main" in text
    assert "https://github.com/me/app/pull/7" in text


def test_format_empty():
    assert format_prs([]) == "No open pull requests from other people."
