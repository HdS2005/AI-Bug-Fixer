import os

from bugfixer.sandbox import run_tests

GOOD = "def add(a, b):\n    return a + b\n"
BAD = "def add(a, b):\n    return a - b\n"
TESTS = "from solution import add\n\ndef test_add():\n    assert add(2, 3) == 5\n"


def test_passing():
    r = run_tests(GOOD, TESTS)
    assert r.passed and r.returncode == 0 and not r.timed_out


def test_failing_includes_assertion_in_output():
    r = run_tests(BAD, TESTS)
    assert not r.passed
    assert "assert" in r.output and "test_add" in r.output


def test_syntax_error_is_a_failure_not_a_crash():
    r = run_tests("def add(a, b:\n", TESTS)
    assert not r.passed and not r.no_tests


def test_no_tests_collected():
    r = run_tests(GOOD, "from solution import add\n")
    assert r.no_tests and not r.passed


def test_infinite_loop_times_out_and_is_killed():
    tests = "def test_hang():\n    while True:\n        pass\n"
    r = run_tests(GOOD, tests, timeout=2)
    assert r.timed_out and not r.passed
    assert r.duration < 8
    assert "timed out" in r.output


def test_secrets_are_not_passed_to_the_child(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "super-secret-value")
    tests = (
        "import os\n"
        "def test_env():\n"
        "    assert 'GEMINI_API_KEY' not in os.environ\n"
        "    assert 'GITHUB_TOKEN' not in os.environ\n"
    )
    assert run_tests(GOOD, tests).passed


def test_runs_in_a_temp_dir_that_is_removed():
    tests = "import os\ndef test_cwd():\n    open('marker.txt', 'w').write(os.getcwd())\n"
    before = set(os.listdir(os.getcwd()))
    assert run_tests(GOOD, tests).passed
    assert set(os.listdir(os.getcwd())) == before  # nothing written next to us
