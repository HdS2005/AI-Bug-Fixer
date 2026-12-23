from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # optional: hosted envs set variables directly
    def load_dotenv(*_a, **_k):
        return False

from .fixer import fix_code
from .llm import LLMError, make_llm


def _read(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def _print_result(res) -> None:
    print(f"\nModel: {res.model}")
    for a in res.attempts:
        state = "PASS" if a.passed else "fail"
        extra = f" ({a.error})" if a.error else ""
        print(f"  attempt {a.number}: {state}{extra}")
    print(f"\n{res.status.upper()}: {res.message}")
    if res.diff:
        print("\n" + res.diff)


def cmd_fix(args) -> int:
    code, tests = _read(args.solution), _read(args.tests)
    res = fix_code(code, tests, make_llm(args.provider), max_attempts=args.attempts,
                   timeout=args.timeout, filename=Path(args.solution).name)
    _print_result(res)
    if res.fixed and args.write:
        Path(args.solution).write_text(res.final_code, encoding="utf-8")
        print(f"\nWrote the fix to {args.solution}")
    elif res.fixed:
        print("\n(Run again with --write to apply it.)")
    return 0 if res.status in ("fixed", "already_passing") else 1


def cmd_pr(args) -> int:
    from .github_pr import GitHubClient, open_fix_pr

    client = GitHubClient(os.getenv("GITHUB_TOKEN", ""))
    base = args.base or client.default_branch(args.repo)
    code, _ = client.get_file(args.repo, args.path, base)
    res = fix_code(code, _read(args.tests), make_llm(args.provider), max_attempts=args.attempts,
                   timeout=args.timeout, filename=Path(args.path).name)
    _print_result(res)
    if not res.fixed:
        print("\nNo verified fix, so no pull request was opened.")
        return 1
    url = open_fix_pr(client, args.repo, args.path, res.final_code, res.diff, res.model, base)
    print(f"\nPull request opened: {url}")
    return 0


def cmd_serve(args) -> int:
    import uvicorn

    uvicorn.run("bugfixer.api:app", host=args.host, port=args.port, reload=False)
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="bugfixer", description="Fix a Python file by running its tests and asking an LLM.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--provider", help="gemini (default) | openai-compat")
        p.add_argument("--attempts", type=int, default=3)
        p.add_argument("--timeout", type=float, default=10.0, help="seconds per test run")

    f = sub.add_parser("fix", help="fix a local file")
    f.add_argument("solution", help="the buggy .py file")
    f.add_argument("tests", help="a pytest file that does 'from solution import ...'")
    f.add_argument("--write", action="store_true", help="overwrite the file with the verified fix")
    common(f)
    f.set_defaults(func=cmd_fix)

    p = sub.add_parser("pr", help="fix a file in a GitHub repo and open a pull request")
    p.add_argument("repo", help="owner/name")
    p.add_argument("path", help="path of the file inside the repo")
    p.add_argument("tests", help="local pytest file for that module")
    p.add_argument("--base", help="base branch (default: the repo's default branch)")
    common(p)
    p.set_defaults(func=cmd_pr)

    s = sub.add_parser("serve", help="start the web UI and API")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8000)
    s.set_defaults(func=cmd_serve)
    return ap


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except LLMError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
