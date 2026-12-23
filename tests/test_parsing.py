from bugfixer.parsing import extract_code


def test_plain_python_fence():
    assert extract_code("Here you go:\n```python\ndef f():\n    return 1\n```\nDone.") == "def f():\n    return 1\n"


def test_untagged_fence():
    assert extract_code("```\nx = 1\n```") == "x = 1\n"


def test_longest_valid_block_wins():
    reply = "Change this:\n```python\nx = 1\n```\nFull file:\n```python\nx = 1\ny = 2\nprint(x + y)\n```"
    assert extract_code(reply) == "x = 1\ny = 2\nprint(x + y)\n"


def test_invalid_block_is_skipped():
    reply = "```python\ndef broken(:\n```\n```python\nx = 1\n```"
    assert extract_code(reply) == "x = 1\n"


def test_prefers_python_tagged_over_other_languages():
    reply = "```bash\npip install pytest and then run it please\n```\n```python\nz = 3\n```"
    assert extract_code(reply) == "z = 3\n"


def test_truncated_reply_without_closing_fence():
    assert extract_code("```python\nx = 1\ny = 2\n") == "x = 1\ny = 2\n"


def test_bare_code_without_fence():
    assert extract_code("def f():\n    return 2\n") == "def f():\n    return 2\n"


def test_prose_only_returns_none():
    assert extract_code("I think the bug is in the loop, you should change it.") is None


def test_empty_and_none_like():
    assert extract_code("") is None
    assert extract_code("   \n ") is None
    assert extract_code("```python\n```") is None
