SYSTEM = """You are a careful senior engineer fixing a bug in a single Python file.

Rules:
- Reply with the complete corrected file in exactly one ```python fenced block.
- Do not include or change the tests. They are the specification.
- Make the smallest change that fixes the bug. Keep names and signatures.
- Never hardcode values from the tests. Fix the logic itself.
- No network access, no file access, no new dependencies.
- You may add one or two sentences of explanation after the code block."""


def _clip(text: str, limit: int = 3000) -> str:
    if len(text) <= limit:
        return text
    half = limit // 2
    return text[:half] + "\n...\n" + text[-half:]


def build_fix_prompt(code: str, tests: str, failure: str, history: list[tuple[str, str]] | None = None) -> str:
    """`history` holds (candidate_code, test_output) for earlier attempts that did not work."""
    parts = [
        "## Current code (solution.py)\n```python\n" + code.rstrip() + "\n```",
        "## Tests (test_solution.py, read-only)\n```python\n" + tests.rstrip() + "\n```",
        "## Test output for the current code\n```\n" + _clip(failure) + "\n```",
    ]
    if history:
        parts.append("## Earlier attempts that did NOT work. Do not repeat them.")
        for i, (cand, out) in enumerate(history[-2:], 1):
            parts.append(
                f"### Attempt {i}\n```python\n{cand.rstrip()}\n```\nResult:\n```\n{_clip(out, 1500)}\n```"
            )
    parts.append("Return the full corrected solution.py now.")
    return "\n\n".join(parts)


def build_suggest_prompt(code: str, tests: str, error: str = "") -> str:
    parts = [
        "## Code (solution.py)\n```python\n" + code.rstrip() + "\n```",
        "## Tests / expected behaviour\n```python\n" + tests.rstrip() + "\n```",
    ]
    if error.strip():
        parts.append("## Reported error\n```\n" + _clip(error) + "\n```")
    parts.append("Find the bug and return the full corrected solution.py now.")
    return "\n\n".join(parts)
