"""The fix loop: run the tests, ask the model, run the tests again, repeat."""

from __future__ import annotations

from dataclasses import dataclass, field

from .diffing import unified_diff
from .llm import LLM, LLMError
from .parsing import extract_code
from .prompts import SYSTEM, build_fix_prompt, build_suggest_prompt
from .sandbox import TestRun, run_tests

# Statuses:
#   already_passing  the tests passed before we changed anything
#   fixed            a candidate made all tests pass (verified by running them)
#   unfixed          every attempt failed
#   no_tests         pytest found no tests, so nothing can be verified
#   llm_error        the model could not be reached
#   suggested        execution is off: a fix was proposed but NOT verified


@dataclass
class Attempt:
    number: int
    reply: str = ""
    code: str | None = None
    run: TestRun | None = None
    error: str | None = None

    @property
    def passed(self) -> bool:
        return bool(self.run and self.run.passed)

    def to_dict(self) -> dict:
        return {
            "number": self.number,
            "passed": self.passed,
            "error": self.error,
            "code": self.code,
            "output": self.run.output if self.run else None,
            "timed_out": bool(self.run and self.run.timed_out),
        }


@dataclass
class FixResult:
    status: str
    original: str
    final_code: str
    diff: str = ""
    baseline: TestRun | None = None
    attempts: list[Attempt] = field(default_factory=list)
    model: str = ""
    message: str = ""
    verified: bool = False

    @property
    def fixed(self) -> bool:
        return self.status == "fixed"

    @property
    def attempts_used(self) -> int:
        return len(self.attempts)

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "verified": self.verified,
            "message": self.message,
            "model": self.model,
            "diff": self.diff,
            "final_code": self.final_code,
            "attempts_used": self.attempts_used,
            "baseline": self.baseline.to_dict() if self.baseline else None,
            "attempts": [a.to_dict() for a in self.attempts],
        }


def fix_code(code: str, tests: str, llm: LLM, max_attempts: int = 3, timeout: float = 10.0,
             filename: str = "solution.py") -> FixResult:
    """Fix `code` so `tests` pass. A fix only counts if the tests actually pass when run."""
    result = FixResult(status="unfixed", original=code, final_code=code, model=getattr(llm, "name", ""))

    baseline = run_tests(code, tests, timeout)
    result.baseline = baseline
    if baseline.passed:
        result.status, result.verified = "already_passing", True
        result.message = "The tests already pass. Nothing to fix."
        return result
    if baseline.no_tests:
        result.status = "no_tests"
        result.message = "pytest found no tests to run. Check that the tests file defines test_ functions."
        return result

    failure = baseline.output
    history: list[tuple[str, str]] = []

    for n in range(1, max_attempts + 1):
        attempt = Attempt(number=n)
        result.attempts.append(attempt)

        try:
            attempt.reply = llm.complete(SYSTEM, build_fix_prompt(code, tests, failure, history))
        except LLMError as exc:
            attempt.error = str(exc)
            result.status = "llm_error"
            result.message = str(exc)
            return result

        candidate = extract_code(attempt.reply)
        if candidate is None:
            attempt.error = "The reply did not contain valid Python code."
            failure = attempt.error
            continue
        attempt.code = candidate

        attempt.run = run_tests(candidate, tests, timeout)
        if attempt.run.passed:
            result.status, result.verified = "fixed", True
            result.final_code = candidate
            result.diff = unified_diff(code, candidate, filename)
            result.message = f"Fixed on attempt {n}. All tests pass."
            return result

        history.append((candidate, attempt.run.output))
        failure = attempt.run.output

    result.message = f"No fix passed the tests after {max_attempts} attempts."
    return result


def suggest_fix(code: str, tests: str, llm: LLM, error: str = "", filename: str = "solution.py") -> FixResult:
    """One model call, no code execution. The result is a suggestion, never marked verified."""
    result = FixResult(status="suggested", original=code, final_code=code, model=getattr(llm, "name", ""))
    attempt = Attempt(number=1)
    result.attempts.append(attempt)
    try:
        attempt.reply = llm.complete(SYSTEM, build_suggest_prompt(code, tests, error))
    except LLMError as exc:
        attempt.error = str(exc)
        result.status, result.message = "llm_error", str(exc)
        return result

    candidate = extract_code(attempt.reply)
    if candidate is None:
        attempt.error = "The reply did not contain valid Python code."
        result.status, result.message = "unfixed", attempt.error
        return result

    attempt.code = candidate
    result.final_code = candidate
    result.diff = unified_diff(code, candidate, filename)
    result.message = "Suggested fix. Code execution is disabled on this server, so it was NOT tested."
    return result
