# Interview notes: AI Bug Fixer

## 30-second pitch
"Most AI debugging tools show you what a model *thinks* the fix is. Mine only accepts a fix if the project's tests actually pass when I run them. If they fail, the failure output goes back to the model and it tries again, up to N times. I built a 20-task benchmark to measure fix rate per model, and I made the execution step safe to expose: it is off by default on the web server."

## What I built
- A fix loop (`bugfixer/fixer.py`): run tests, prompt with code + tests + failure output, extract the code, run tests again, feed failures back.
- A runner (`sandbox.py`) that executes tests in a temp dir with a timeout, kills the whole process group on hang, drops API keys from the environment, and sets CPU/memory/file limits on Linux/macOS.
- A provider interface with Gemini and any OpenAI-compatible API, plus retries with exponential backoff, so I can compare models.
- A benchmark of 20 small bugs, each validated: the buggy version must fail and the reference must pass.
- FastAPI + a small UI, a CLI, and a pull-request command that opens a PR only for verified fixes.
- 75 tests that run without network, using a scripted fake model.

## Decisions worth explaining
1. **Verification over trust.** "The model says it's fixed" is not evidence. Tests passing is. A reply with no valid Python, or code that still fails, is just a failed attempt.
2. **Feed failures back.** The second prompt contains the previous candidate and its test output, and says not to repeat it. That is what makes retries useful instead of random.
3. **LLM behind an interface.** Tests use a scripted model, so the whole loop is tested deterministically. Adding Groq or Ollama needed no change to the loop.
4. **Benchmark validity.** A benchmark whose "fix" doesn't pass its own tests is meaningless, so a test asserts every task fails when buggy and passes with the reference. `oracle` (expect 100%) and `noop` (expect 0%) providers check the pipeline end to end.
5. **Execution is dangerous.** Running user-supplied code on a server is RCE. So `ALLOW_EXECUTION` is off by default; the hosted demo only returns an unverified suggestion and labels it as one.

## Honest limits (say these before they ask)
- Process isolation, not a real sandbox. For a public service I would run each job in a container with no network and tight limits.
- Tests define "correct". Weak tests can accept a wrong fix, and a model can special-case test inputs. I mitigate with several cases per task and a prompt rule, not a guarantee.
- 20 short single-file bugs is a small, easy benchmark. A high fix rate here does not mean it handles real repositories.
- It repairs bugs that tests already expose. It does not find bugs from scratch.
- Single Python file; no multi-file context or retrieval yet.

## Likely questions
**How do you stop the model from cheating by hardcoding test values?** The prompt forbids it, tests have multiple cases, and I say plainly it cannot be fully prevented. A stronger fix: hidden held-out tests the model never sees.

**What happens if the code has an infinite loop?** The run times out, the process group is killed, and the timeout message is fed back as the failure. There is a test for it.

**Why not ask the model to write the tests?** Then the model grades itself. Here the human's tests are the spec.

**How would you scale it?** Queue the jobs, run each in an ephemeral container with no network, cache by (code, tests, model) hash, and cap spend per user.

**What did the first version get wrong?** (The original prototype.) It wrote the model's raw reply straight into files without checking it ran, imported a function that did not exist, used retired model names and had no tests. Rewriting it around verification is the project.

**What would you do next?** Held-out tests, multi-file context, JavaScript support, and a bigger benchmark taken from real open-source bug-fix commits.

## Numbers to quote
Only quote numbers from your own run in `bench/RESULTS.md`, with the model name and the date. If you did not run a real model, do not claim a fix rate.
