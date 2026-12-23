import base64
import json

import httpx
import pytest

from bugfixer.github_pr import GitHubClient, GitHubError, open_fix_pr


def test_pull_request_flow_makes_the_right_calls_in_order():
    calls = []

    def handler(request: httpx.Request):
        body = json.loads(request.content) if request.content else None
        calls.append((request.method, request.url.path, body))
        p = request.url.path
        if request.method == "GET" and p == "/repos/o/r":
            return httpx.Response(200, json={"default_branch": "main"})
        if request.method == "GET" and p == "/repos/o/r/contents/app/util.py":
            return httpx.Response(200, json={"encoding": "base64", "sha": "filesha",
                                             "content": base64.b64encode(b"old").decode()})
        if request.method == "GET" and p == "/repos/o/r/git/ref/heads/main":
            return httpx.Response(200, json={"object": {"sha": "basesha"}})
        if request.method == "POST" and p == "/repos/o/r/git/refs":
            return httpx.Response(201, json={})
        if request.method == "PUT" and p == "/repos/o/r/contents/app/util.py":
            return httpx.Response(200, json={})
        if request.method == "POST" and p == "/repos/o/r/pulls":
            return httpx.Response(201, json={"html_url": "https://github.com/o/r/pull/7"})
        return httpx.Response(404, json={"message": "unexpected " + p})

    client = GitHubClient("tok", transport=httpx.MockTransport(handler))
    url = open_fix_pr(client, "o/r", "app/util.py", "new code\n", "-old\n+new\n", "gemini/x")

    assert url == "https://github.com/o/r/pull/7"
    methods = [(m, p) for m, p, _ in calls]
    assert methods[-3:] == [("POST", "/repos/o/r/git/refs"), ("PUT", "/repos/o/r/contents/app/util.py"),
                            ("POST", "/repos/o/r/pulls")]
    ref_body = next(b for m, p, b in calls if p == "/repos/o/r/git/refs")
    assert ref_body["ref"].startswith("refs/heads/ai-bugfix/") and ref_body["sha"] == "basesha"
    put_body = next(b for m, p, b in calls if m == "PUT")
    assert base64.b64decode(put_body["content"]) == b"new code\n"
    assert put_body["sha"] == "filesha" and put_body["branch"] == ref_body["ref"].removeprefix("refs/heads/")
    pr_body = next(b for m, p, b in calls if p.endswith("/pulls"))
    assert pr_body["base"] == "main" and "-old" in pr_body["body"]


def test_http_errors_surface_without_the_token():
    client = GitHubClient("tok-secret", transport=httpx.MockTransport(lambda r: httpx.Response(403, text="forbidden")))
    with pytest.raises(GitHubError) as exc:
        client.default_branch("o/r")
    assert "403" in str(exc.value) and "tok-secret" not in str(exc.value)


def test_token_is_required():
    with pytest.raises(GitHubError, match="GITHUB_TOKEN"):
        GitHubClient("")
