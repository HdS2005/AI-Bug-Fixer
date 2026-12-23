"""FastAPI app: a small JSON API plus a single-page UI.

Execution safety: running someone else's code on your server is remote code execution.
`ALLOW_EXECUTION` is OFF unless you set it to 1. When off, /api/fix only asks the model for a
suggestion and marks it "not verified". Turn it on for local use only.
"""

from __future__ import annotations

import os
import time
from collections import defaultdict, deque
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # optional: hosted envs set variables directly
    def load_dotenv(*_a, **_k):
        return False
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from .fixer import fix_code, suggest_fix
from .llm import LLM, LLMConfigError, make_llm

load_dotenv()

STATIC = Path(__file__).parent / "static"
EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "bench" / "tasks"
MAX_CHARS = 20_000

app = FastAPI(title="AI Bug Fixer", docs_url="/docs")


def execution_allowed() -> bool:
    return os.getenv("ALLOW_EXECUTION", "0").strip().lower() in ("1", "true", "yes")


def get_llm() -> LLM:
    return make_llm()


class _RateLimiter:
    """Sliding window per client IP. Protects your API quota; not a security control."""

    def __init__(self):
        self.hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, limit: int, window: float = 3600.0) -> bool:
        now = time.monotonic()
        q = self.hits[key]
        while q and now - q[0] > window:
            q.popleft()
        if len(q) >= limit:
            return False
        q.append(now)
        return True


limiter = _RateLimiter()


def _client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


class FixRequest(BaseModel):
    code: str = Field(min_length=1, max_length=MAX_CHARS)
    tests: str = Field(default="", max_length=MAX_CHARS)
    error: str = Field(default="", max_length=MAX_CHARS)  # used only when execution is disabled
    max_attempts: int = Field(default=3, ge=1, le=5)


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/config")
def config():
    return {
        "execution": execution_allowed(),
        "provider": os.getenv("LLM_PROVIDER", "gemini"),
        "model": os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite") if os.getenv("LLM_PROVIDER", "gemini") == "gemini" else os.getenv("LLM_MODEL", ""),
    }


@app.get("/api/examples")
def examples():
    out = []
    if EXAMPLES_DIR.is_dir():
        for d in sorted(p for p in EXAMPLES_DIR.iterdir() if p.is_dir()):
            out.append({
                "name": d.name.split("_", 1)[-1],
                "code": (d / "solution.py").read_text(encoding="utf-8"),
                "tests": (d / "test_solution.py").read_text(encoding="utf-8"),
            })
    return out


@app.post("/api/fix")
def fix(req: FixRequest, request: Request, llm: LLM = Depends(get_llm)):
    limit = int(os.getenv("RATE_LIMIT_PER_HOUR", "20"))
    if not limiter.check(_client_ip(request), limit):
        raise HTTPException(429, f"Rate limit: {limit} requests per hour. Try again later.")

    if execution_allowed():
        if not req.tests.strip():
            raise HTTPException(422, "Tests are required: a fix is only accepted when the tests pass.")
        result = fix_code(req.code, req.tests, llm, max_attempts=req.max_attempts)
    else:
        result = suggest_fix(req.code, req.tests, llm, error=req.error)
    return result.to_dict()


@app.exception_handler(LLMConfigError)
async def _config_error(_: Request, exc: LLMConfigError):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")
