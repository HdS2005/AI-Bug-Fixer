"""Pull the corrected Python file out of an LLM reply."""

import ast
import re

_FENCE = re.compile(r"```[ \t]*([A-Za-z0-9_+-]*)[ \t]*\r?\n(.*?)```", re.DOTALL)
_PY_TAGS = {"python", "py", "python3"}


def _valid(code: str) -> bool:
    try:
        ast.parse(code)
        return True
    except (SyntaxError, ValueError):
        return False


def extract_code(reply: str) -> str | None:
    """Return the longest syntactically valid Python block in `reply`, or None.

    Models answer in different shapes: a fenced ```python block, an untagged block,
    several blocks (explanation snippets plus the full file), a reply cut off before
    the closing fence, or bare code. The full file is nearly always the longest block.
    """
    if not reply or not reply.strip():
        return None

    blocks = _FENCE.findall(reply)
    tagged = [body for lang, body in blocks if lang.lower() in _PY_TAGS]
    candidates = tagged or [body for _, body in blocks]

    if not candidates:
        raw = reply.strip()
        if raw.startswith("```"):  # opening fence but no closing one (truncated reply)
            raw = raw.split("\n", 1)[1] if "\n" in raw else ""
            raw = raw.removesuffix("```")
        candidates = [raw]

    for body in sorted(candidates, key=len, reverse=True):
        if body.strip() and _valid(body):
            return body.rstrip() + "\n"
    return None
