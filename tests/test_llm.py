import json

import httpx
import pytest

from bugfixer.llm import GeminiLLM, LLMConfigError, LLMError, OpenAICompatLLM, _with_retries, make_llm


def test_retries_then_succeeds():
    calls, sleeps = [], []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise RuntimeError("429")
        return "ok"

    assert _with_retries(flaky, attempts=3, base_delay=1, sleep=sleeps.append) == "ok"
    assert sleeps == [1, 2]  # exponential backoff


def test_gives_up_with_llm_error():
    with pytest.raises(LLMError, match="after 2 attempts"):
        _with_retries(lambda: (_ for _ in ()).throw(RuntimeError("boom")), attempts=2, sleep=lambda s: None)


def test_config_errors_are_not_retried():
    sleeps = []

    def bad():
        raise LLMConfigError("no key")

    with pytest.raises(LLMConfigError):
        _with_retries(bad, attempts=3, sleep=sleeps.append)
    assert sleeps == []


def test_gemini_requires_a_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    with pytest.raises(LLMConfigError, match="GEMINI_API_KEY"):
        GeminiLLM()


def test_gemini_model_is_configurable(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test-model")
    assert GeminiLLM().name == "gemini/gemini-test-model"


def _transport(handler):
    return httpx.MockTransport(handler)


def test_openai_compat_request_and_parse():
    seen = {}

    def handler(request: httpx.Request):
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"choices": [{"message": {"content": "hello"}}]})

    llm = OpenAICompatLLM("https://api.example.com/v1/", "sk-test", "m1", transport=_transport(handler))
    assert llm.complete("sys", "user text") == "hello"
    assert seen["url"] == "https://api.example.com/v1/chat/completions"
    assert seen["auth"] == "Bearer sk-test"
    assert seen["body"]["model"] == "m1"
    assert seen["body"]["messages"][0] == {"role": "system", "content": "sys"}


def test_openai_compat_http_error_does_not_leak_the_key(monkeypatch):
    monkeypatch.setattr("bugfixer.llm.time.sleep", lambda s: None)
    llm = OpenAICompatLLM("https://x/v1", "sk-secret", "m", transport=_transport(lambda r: httpx.Response(401, text="bad key")))
    with pytest.raises(LLMError) as exc:
        llm.complete("s", "p")
    assert "401" in str(exc.value) and "sk-secret" not in str(exc.value)


def test_openai_compat_needs_url_and_model(monkeypatch):
    for k in ("LLM_BASE_URL", "LLM_MODEL", "LLM_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    with pytest.raises(LLMConfigError):
        OpenAICompatLLM()


def test_make_llm_unknown_provider():
    with pytest.raises(LLMConfigError, match="Unknown provider"):
        make_llm("nope")
