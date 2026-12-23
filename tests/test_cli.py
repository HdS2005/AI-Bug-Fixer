from bugfixer import cli
from bugfixer.llm import ScriptedLLM

BUGGY = "def add(a, b):\n    return a - b\n"
TESTS = "from solution import add\n\ndef test_add():\n    assert add(2, 3) == 5\n"
REPLY = "```python\ndef add(a, b):\n    return a + b\n```"


def _setup(tmp_path, monkeypatch, replies):
    (tmp_path / "solution.py").write_text(BUGGY)
    (tmp_path / "test_solution.py").write_text(TESTS)
    monkeypatch.setattr(cli, "make_llm", lambda provider=None: ScriptedLLM(replies))


def test_fix_does_not_modify_the_file_without_write(tmp_path, monkeypatch, capsys):
    _setup(tmp_path, monkeypatch, [REPLY])
    rc = cli.main(["fix", str(tmp_path / "solution.py"), str(tmp_path / "test_solution.py")])
    assert rc == 0 and (tmp_path / "solution.py").read_text() == BUGGY
    assert "FIXED" in capsys.readouterr().out


def test_fix_with_write_applies_the_verified_fix(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, [REPLY])
    rc = cli.main(["fix", str(tmp_path / "solution.py"), str(tmp_path / "test_solution.py"), "--write"])
    assert rc == 0 and "a + b" in (tmp_path / "solution.py").read_text()


def test_failed_fix_returns_nonzero_and_leaves_the_file_alone(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, ["```python\ndef add(a, b):\n    return 0\n```"])
    rc = cli.main(["fix", str(tmp_path / "solution.py"), str(tmp_path / "test_solution.py"), "--write", "--attempts", "1"])
    assert rc == 1 and (tmp_path / "solution.py").read_text() == BUGGY
