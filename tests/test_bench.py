import pytest

from bench.run_bench import main as bench_main
from bench.run_bench import summarise
from bench.tasks import load_tasks
from bugfixer.sandbox import run_tests

TASKS = load_tasks()


def test_there_are_twenty_tasks_with_unique_names():
    assert len(TASKS) == 20
    assert len({t.name for t in TASKS}) == 20


@pytest.mark.parametrize("task", TASKS, ids=lambda t: t.id)
def test_each_task_is_a_real_bug_with_a_valid_fix(task):
    """The benchmark is only meaningful if the bug really fails and the reference really passes."""
    assert not run_tests(task.code, task.tests, timeout=5).passed, "buggy code must fail its tests"
    assert run_tests(task.reference, task.tests, timeout=5).passed, "reference must pass its tests"


def test_oracle_run_fixes_everything_and_noop_fixes_nothing(capsys):
    assert bench_main(["--provider", "oracle", "--timeout", "5", "--no-save"]) == 0
    assert "fixed 20/20" in capsys.readouterr().out
    assert bench_main(["--provider", "noop", "--attempts", "1", "--timeout", "5", "--no-save"]) == 0
    assert "fixed 0/20" in capsys.readouterr().out


def test_summary_math():
    rows = [
        {"fixed": True, "attempts_used": 1, "category": "a"},
        {"fixed": True, "attempts_used": 3, "category": "a"},
        {"fixed": False, "attempts_used": 3, "category": "b"},
        {"fixed": False, "attempts_used": 3, "category": "b"},
    ]
    s = summarise(rows, attempts=3)
    assert (s["fixed"], s["fix_rate"], s["first_try"], s["avg_attempts_when_fixed"]) == (2, 50.0, 1, 2.0)
    assert s["by_category"] == {"a": "2/2", "b": "0/2"}
