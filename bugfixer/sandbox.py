"""Run a candidate solution against its tests in a throwaway directory.

This is process isolation, not a security boundary: the code runs as the current user,
with a timeout, a scrubbed environment (no API keys) and, on Linux/macOS, CPU, memory and
file-size limits. Do not point it at code you would not run yourself. See README, "Safety".
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path

SOLUTION_FILE = "solution.py"
TEST_FILE = "test_solution.py"
MAX_OUTPUT_CHARS = 6000

# Applied inside the child before pytest starts (POSIX only; `resource` does not exist on Windows).
_LAUNCHER = """
import sys
try:
    import resource
    cpu = int(sys.argv[1])
    resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu))
    resource.setrlimit(resource.RLIMIT_AS, (2 * 1024**3, 2 * 1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (10 * 1024**2, 10 * 1024**2))
except Exception:
    pass
import pytest
sys.exit(pytest.main(sys.argv[2:]))
"""


@dataclass
class TestRun:
    __test__ = False  # not a pytest test class, despite the name

    passed: bool
    returncode: int
    output: str
    timed_out: bool = False
    duration: float = 0.0

    @property
    def no_tests(self) -> bool:
        return self.returncode == 5  # pytest: "no tests collected"

    def to_dict(self) -> dict:
        return asdict(self)


def _clip(text: str, limit: int = MAX_OUTPUT_CHARS) -> str:
    if len(text) <= limit:
        return text
    half = limit // 2
    return text[:half] + "\n...[output truncated]...\n" + text[-half:]


def _child_env() -> dict[str, str]:
    """Whitelist only what Python needs. API keys and tokens are never passed down."""
    env = {"PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0", "PYTHONIOENCODING": "utf-8"}
    for key in ("PATH", "SYSTEMROOT", "TEMP", "TMP", "TMPDIR", "LANG", "LC_ALL"):
        if key in os.environ:
            env[key] = os.environ[key]
    return env


def run_tests(code: str, tests: str, timeout: float = 10.0) -> TestRun:
    """Write `code` and `tests` to a temp dir and run pytest on them."""
    with tempfile.TemporaryDirectory(prefix="bugfixer_") as tmp:
        root = Path(tmp)
        (root / SOLUTION_FILE).write_text(code, encoding="utf-8")
        (root / TEST_FILE).write_text(tests, encoding="utf-8")

        cmd = [
            sys.executable, "-c", _LAUNCHER, str(int(timeout) + 2),
            "-q", "--tb=short", "--no-header", "-p", "no:cacheprovider", TEST_FILE,
        ]
        popen_kwargs: dict = {}
        if os.name == "posix":
            popen_kwargs["start_new_session"] = True  # own process group so we can kill children too
        elif os.name == "nt":
            popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP

        start = time.monotonic()
        proc = subprocess.Popen(
            cmd, cwd=tmp, env=_child_env(), stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **popen_kwargs,
        )
        timed_out = False
        try:
            out, _ = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            if os.name == "posix":
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            else:
                proc.kill()
            out, _ = proc.communicate()
        duration = time.monotonic() - start

    text = (out or b"").decode("utf-8", errors="replace")
    if timed_out:
        text = _clip(text) + f"\n[timed out after {timeout:g}s: the code is too slow or loops forever]"
        return TestRun(False, -9, text, True, duration)
    return TestRun(proc.returncode == 0, proc.returncode, _clip(text), False, duration)
