# AI Bug Fixer

Give it a buggy Python file and the tests it should pass. It asks an LLM for a fix, **runs the tests on the fix**, and only reports success if they pass. If they don't, it feeds the failure back to the model and tries again.

The point of the project is the verification loop and the measurement around it, not the prompt.

```
 buggy code + tests
        │
        ▼
  run tests (sandbox) ── pass ──► "already passing"
        │ fail
        ▼
  prompt = code + tests + failure output (+ earlier failed attempts)
        │
        ▼
      LLM ──► extract code block ──► valid Python? ──no──► counts as a failed attempt
                                        │ yes
                                        ▼
                              run tests on the candidate
                                        │
                     pass ◄─────────────┴─────────────► fail: feed output back, retry (max N)
                      │
                      ▼
             unified diff + verified fix
```

## Why it is different from "paste code into ChatGPT"

| | Prompt only | This project |
|---|---|---|
| Is the fix correct? | The model says so | The tests pass when run |
| Model replies with prose / broken code | You find out later | Rejected, counted as a failed attempt |
| First fix wrong | You start over | Failure output goes back to the model automatically |
| "How good is it?" | Vibes | 20-task benchmark with a fix rate per model |

## Quick start

```bash
git clone https://github.com/HdS2005/AI-Bug-Fixer.git
cd AI-Bug-Fixer
python -m venv venv
.\venv\Scripts\Activate.ps1   # Windows PowerShell.  macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env         # macOS/Linux: cp .env.example .env   (run this ONCE, it overwrites .env)
# edit .env: set GEMINI_API_KEY (free key: https://aistudio.google.com/apikey)
```

**Web UI** (runs your tests, so use it on your own machine):

```bash
$env:ALLOW_EXECUTION = "1"     # Windows PowerShell.  macOS/Linux: export ALLOW_EXECUTION=1
python -m bugfixer serve       # open http://127.0.0.1:8000
```

**Command line:**

```bash
python -m bugfixer fix path/to/solution.py path/to/test_solution.py --write
```

The tests file imports the code as `from solution import ...`. Examples are in `bench/tasks/`.

**Open a pull request with a verified fix** (needs `GITHUB_TOKEN` in `.env`):

```bash
python -m bugfixer pr owner/repo path/in/repo/module.py local_tests.py
```

No verified fix means no pull request.

## Benchmark

20 small buggy programs, each with tests and a known-correct reference. Bug types: off-by-one, wrong comparison, mutable default argument, shared class state, mutation while iterating, dropped tail, wrong base case, integer division, recursion depth, a slow algorithm that times out, and more.

```bash
python -m bench.run_bench --provider gemini --delay 2     # --delay for free-tier rate limits
python -m bench.run_bench --provider openai-compat        # compare another model (Groq, OpenRouter, Ollama...)
```

Every run is saved to `bench/results/` and `bench/RESULTS.md` is rebuilt as a comparison table.

The tasks are validated by the test suite: each buggy version must fail its tests and each reference must pass. Two sanity providers prove the pipeline itself is sound. `oracle` returns the reference fix (expect 20/20) and `noop` returns the buggy code unchanged (expect 0/20). Both are checked in `bench/RESULTS.md`. **They are not model results.** Run a real provider to get those, and read the numbers as a small, easy benchmark: 20 short single-file bugs say little about large real-world repositories.

## Safety

Running model-written code against user-supplied tests is remote code execution if you expose it.

- The test run happens in a temp directory, in a separate process group, with a timeout (the whole group is killed), an environment with **no API keys**, and on Linux/macOS CPU, memory and file-size limits.
- This is process isolation, **not a sandbox you can trust with strangers' code**. No network or filesystem isolation.
- Because of that, the web server **does not execute anything unless `ALLOW_EXECUTION=1`**. With it off (the default) the UI still works but only returns an unverified suggestion and says so.
- Per-IP rate limit (`RATE_LIMIT_PER_HOUR`) and input size caps protect your API quota.
- For a public demo with execution, run each request in a container with no network (for example `docker run --network none --memory 256m`).

## Known limits

- Single Python file plus a pytest file. No multi-file repositories, no JavaScript.
- A fix is only as good as the tests. Weak tests can accept a wrong fix, and a model can special-case test inputs. The prompt forbids it and the benchmark tests use several cases, but nothing can fully prevent it.
- It fixes bugs that tests already expose. It does not discover bugs from code alone (the `suggestion` mode tries, unverified).
- Model names change. Set `GEMINI_MODEL` in `.env` to a current model if the default is retired.

## Project layout

```
bugfixer/
  fixer.py      the fix loop (fix_code) and unverified suggest_fix
  sandbox.py    runs pytest in a temp dir with timeout, env scrubbing, limits
  llm.py        Gemini, OpenAI-compatible and scripted providers, retries with backoff
  parsing.py    pulls valid Python out of a model reply
  prompts.py    system and fix prompts
  api.py        FastAPI app, rate limiter, execution switch
  static/       single-page UI
  github_pr.py  opens a pull request through the GitHub REST API
  cli.py        fix / pr / serve commands
bench/          20 tasks, runner, results
tests/          pytest suite (75 tests, no network needed)
```

```bash
python -m pytest -q
```

The test suite uses a scripted fake model, so it needs no API key and makes no network calls.

## Deploy

The hosted demo should run in suggestion mode (`ALLOW_EXECUTION` unset). On Render: Build `pip install -r requirements.txt`, Start `uvicorn bugfixer.api:app --host 0.0.0.0 --port $PORT`, env `GEMINI_API_KEY`.
