import pytest
from fastapi.testclient import TestClient

from bugfixer import api
from bugfixer.llm import LLMConfigError, ScriptedLLM

BUGGY = "def add(a, b):\n    return a - b\n"
TESTS = "from solution import add\n\ndef test_add():\n    assert add(2, 3) == 5\n"
FIXED_REPLY = "```python\ndef add(a, b):\n    return a + b\n```"


@pytest.fixture
def client(monkeypatch):
    api.limiter.hits.clear()
    monkeypatch.setenv("RATE_LIMIT_PER_HOUR", "100")
    holder = {"llm": ScriptedLLM([FIXED_REPLY])}
    api.app.dependency_overrides[api.get_llm] = lambda: holder["llm"]
    c = TestClient(api.app)
    c.holder = holder
    yield c
    api.app.dependency_overrides.clear()


def test_ui_and_health(client):
    assert client.get("/api/health").json() == {"ok": True}
    page = client.get("/")
    assert page.status_code == 200 and "AI Bug Fixer" in page.text


def test_examples_come_from_the_benchmark(client):
    items = client.get("/api/examples").json()
    assert len(items) == 20 and {"name", "code", "tests"} <= set(items[0])


def test_execution_off_by_default_returns_unverified_suggestion(client, monkeypatch):
    monkeypatch.delenv("ALLOW_EXECUTION", raising=False)
    assert client.get("/api/config").json()["execution"] is False
    body = client.post("/api/fix", json={"code": BUGGY, "tests": TESTS}).json()
    assert body["status"] == "suggested" and body["verified"] is False
    assert body["baseline"] is None  # nothing was executed


def test_execution_on_verifies_the_fix(client, monkeypatch):
    monkeypatch.setenv("ALLOW_EXECUTION", "1")
    body = client.post("/api/fix", json={"code": BUGGY, "tests": TESTS}).json()
    assert body["status"] == "fixed" and body["verified"] is True
    assert "+    return a + b" in body["diff"]


def test_execution_on_requires_tests(client, monkeypatch):
    monkeypatch.setenv("ALLOW_EXECUTION", "1")
    r = client.post("/api/fix", json={"code": BUGGY, "tests": "  "})
    assert r.status_code == 422


def test_input_limits(client):
    assert client.post("/api/fix", json={"code": "x" * 20_001, "tests": TESTS}).status_code == 422
    assert client.post("/api/fix", json={"code": "", "tests": TESTS}).status_code == 422
    assert client.post("/api/fix", json={"code": BUGGY, "tests": TESTS, "max_attempts": 99}).status_code == 422


def test_rate_limit(client, monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_HOUR", "2")
    client.holder["llm"] = ScriptedLLM([FIXED_REPLY] * 5)
    codes = [client.post("/api/fix", json={"code": BUGGY, "tests": TESTS}).status_code for _ in range(3)]
    assert codes == [200, 200, 429]


def test_missing_api_key_gives_a_clear_503(monkeypatch):
    api.limiter.hits.clear()

    def no_key():
        raise LLMConfigError("GEMINI_API_KEY is not set.")

    api.app.dependency_overrides[api.get_llm] = no_key
    try:
        r = TestClient(api.app).post("/api/fix", json={"code": BUGGY, "tests": TESTS})
        assert r.status_code == 503 and "GEMINI_API_KEY" in r.json()["detail"]
    finally:
        api.app.dependency_overrides.clear()
