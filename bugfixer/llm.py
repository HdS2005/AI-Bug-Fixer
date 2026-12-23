"""LLM providers behind one tiny interface: complete(system, prompt) -> str.

Anything with a `name` and a `complete` method works, so adding a provider is ~20 lines
and the tests use a scripted fake instead of a network call.
"""

from __future__ import annotations

import os
import time
from typing import Callable, Protocol


class LLMError(RuntimeError):
    pass


class LLMConfigError(LLMError):
    pass


class LLM(Protocol):
    name: str

    def complete(self, system: str, prompt: str) -> str: ...


def _with_retries(fn: Callable[[], str], attempts: int = 3, base_delay: float = 1.5,
                  sleep: Callable[[float], None] = time.sleep) -> str:
    """Retry transient failures (rate limits, 5xx, network blips) with exponential backoff."""
    last: Exception | None = None
    for i in range(attempts):
        try:
            return fn()
        except LLMConfigError:
            raise
        except Exception as exc:  # noqa: BLE001 - providers raise many different types
            last = exc
            if i < attempts - 1:
                sleep(base_delay * (2 ** i))
    raise LLMError(f"LLM call failed after {attempts} attempts: {last}") from last


class GeminiLLM:
    """Google Gemini via the `google-genai` SDK. Set GEMINI_API_KEY (and optionally GEMINI_MODEL)."""

    def __init__(self, api_key: str | None = None, model: str | None = None, temperature: float = 0.2):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not self.api_key:
            raise LLMConfigError("GEMINI_API_KEY is not set. Put it in .env (see .env.example).")
        self.model = model or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        self.temperature = temperature
        self.name = f"gemini/{self.model}"
        self._client = None

    def complete(self, system: str, prompt: str) -> str:
        from google import genai  # imported lazily so tests and other providers don't need it
        from google.genai import types

        if self._client is None:
            self._client = genai.Client(api_key=self.api_key)

        def call() -> str:
            resp = self._client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(system_instruction=system, temperature=self.temperature),
            )
            return resp.text or ""

        return _with_retries(call)


class OpenAICompatLLM:
    """Any OpenAI-compatible /chat/completions endpoint (Groq, OpenRouter, Together, Ollama, ...).

    Env: LLM_BASE_URL (e.g. https://api.groq.com/openai/v1), LLM_API_KEY, LLM_MODEL.
    """

    def __init__(self, base_url: str | None = None, api_key: str | None = None, model: str | None = None,
                 temperature: float = 0.2, transport=None, timeout: float = 90.0):
        self.base_url = (base_url or os.getenv("LLM_BASE_URL") or "").rstrip("/")
        self.api_key = api_key or os.getenv("LLM_API_KEY") or ""
        self.model = model or os.getenv("LLM_MODEL") or ""
        if not self.base_url or not self.model:
            raise LLMConfigError("Set LLM_BASE_URL and LLM_MODEL (and LLM_API_KEY) for the openai-compat provider.")
        self.temperature = temperature
        self.name = f"openai-compat/{self.model}"
        self._transport = transport
        self._timeout = timeout

    def complete(self, system: str, prompt: str) -> str:
        import httpx

        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        body = {
            "model": self.model,
            "temperature": self.temperature,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        }

        def call() -> str:
            with httpx.Client(transport=self._transport, timeout=self._timeout) as client:
                resp = client.post(f"{self.base_url}/chat/completions", headers=headers, json=body)
            if resp.status_code >= 400:
                raise LLMError(f"HTTP {resp.status_code}: {resp.text[:300]}")
            try:
                return resp.json()["choices"][0]["message"]["content"] or ""
            except (KeyError, IndexError, ValueError) as exc:
                raise LLMError(f"Unexpected response shape: {resp.text[:300]}") from exc

        return _with_retries(call)


class ScriptedLLM:
    """Replies from a fixed list, in order. Used by tests and by the benchmark's sanity checks."""

    def __init__(self, replies: list[str], name: str = "scripted"):
        self.replies = list(replies)
        self.name = name
        self.calls: list[tuple[str, str]] = []

    def complete(self, system: str, prompt: str) -> str:
        self.calls.append((system, prompt))
        if not self.replies:
            raise LLMError("ScriptedLLM ran out of replies")
        return self.replies.pop(0)


def make_llm(provider: str | None = None) -> LLM:
    provider = (provider or os.getenv("LLM_PROVIDER") or "gemini").lower()
    if provider == "gemini":
        return GeminiLLM()
    if provider in ("openai-compat", "openai"):
        return OpenAICompatLLM()
    raise LLMConfigError(f"Unknown provider '{provider}'. Use 'gemini' or 'openai-compat'.")
