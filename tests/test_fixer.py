from bugfixer.fixer import fix_code, suggest_fix
from bugfixer.llm import LLMError, ScriptedLLM

BUGGY = "def add(a, b):\n    return a - b\n"
TESTS = "from solution import add\n\ndef test_add():\n    assert add(2, 3) == 5\n    assert add(-1, 1) == 0\n"


def fence(code):
    return f"```python\n{code}```"


FIXED = "def add(a, b):\n    return a + b\n"
STILL_WRONG = "def add(a, b):\n    return a * b\n"


def test_fixed_on_first_attempt():
    res = fix_code(BUGGY, TESTS, ScriptedLLM([fence(FIXED)]))
    assert res.status == "fixed" and res.verified and res.attempts_used == 1
    assert res.final_code == FIXED
    assert "-    return a - b" in res.diff and "+    return a + b" in res.diff


def test_retries_after_a_wrong_fix_and_shows_the_model_why():
    llm = ScriptedLLM([fence(STILL_WRONG), fence(FIXED)])
    res = fix_code(BUGGY, TESTS, llm, max_attempts=3)
    assert res.status == "fixed" and res.attempts_used == 2
    assert [a.passed for a in res.attempts] == [False, True]
    second_prompt = llm.calls[1][1]
    assert "Earlier attempts that did NOT work" in second_prompt
    assert "return a * b" in second_prompt  # the failed candidate is shown back to the model


def test_reply_without_code_counts_as_a_failed_attempt():
    llm = ScriptedLLM(["The bug is the minus sign, change it to plus.", fence(FIXED)])
    res = fix_code(BUGGY, TESTS, llm)
    assert res.status == "fixed" and res.attempts_used == 2
    assert res.attempts[0].error and res.attempts[0].run is None


def test_gives_up_after_max_attempts_and_never_claims_success():
    llm = ScriptedLLM([fence(STILL_WRONG)] * 3)
    res = fix_code(BUGGY, TESTS, llm, max_attempts=3)
    assert res.status == "unfixed" and not res.verified
    assert res.final_code == BUGGY and res.diff == ""
    assert res.attempts_used == 3


def test_a_model_that_edits_nothing_is_not_a_fix():
    res = fix_code(BUGGY, TESTS, ScriptedLLM([fence(BUGGY)] * 2), max_attempts=2)
    assert res.status == "unfixed"


def test_already_passing_makes_no_model_call():
    llm = ScriptedLLM([])
    res = fix_code(FIXED, TESTS, llm)
    assert res.status == "already_passing" and llm.calls == []


def test_no_tests_makes_no_model_call():
    llm = ScriptedLLM([])
    res = fix_code(BUGGY, "from solution import add\n", llm)
    assert res.status == "no_tests" and llm.calls == []


def test_model_error_is_reported():
    class Down:
        name = "down"

        def complete(self, system, prompt):
            raise LLMError("quota exceeded")

    res = fix_code(BUGGY, TESTS, Down())
    assert res.status == "llm_error" and "quota exceeded" in res.message


def test_candidate_that_hangs_is_rejected():
    hang = "def add(a, b):\n    while True:\n        pass\n"
    res = fix_code(BUGGY, TESTS, ScriptedLLM([fence(hang)]), max_attempts=1, timeout=2)
    assert res.status == "unfixed" and res.attempts[0].run.timed_out


def test_hardcoding_the_expected_values_is_rejected_by_more_tests():
    # A model that special-cases one test input still fails the other assertion.
    cheat = "def add(a, b):\n    return 5\n"
    res = fix_code(BUGGY, TESTS, ScriptedLLM([fence(cheat)]), max_attempts=1)
    assert res.status == "unfixed"


def test_suggest_fix_never_runs_code_and_is_never_verified():
    res = suggest_fix(BUGGY, TESTS, ScriptedLLM([fence(FIXED)]))
    assert res.status == "suggested" and not res.verified
    assert res.attempts[0].run is None
    assert res.final_code == FIXED and "+    return a + b" in res.diff


def test_suggest_fix_without_code_in_reply():
    res = suggest_fix(BUGGY, TESTS, ScriptedLLM(["no idea"]))
    assert res.status == "unfixed"


def test_result_serialises_to_json_types():
    import json
    res = fix_code(BUGGY, TESTS, ScriptedLLM([fence(FIXED)]))
    assert json.loads(json.dumps(res.to_dict()))["status"] == "fixed"
