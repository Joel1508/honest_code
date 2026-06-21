# HonestCode-Bench

HonestCode-Bench is a benchmark that measures **test-gaming** (a form of specification gaming) in coding agents. Existing coding benchmarks like SWE-bench and HumanEval ask "did the agent solve the task?" — but they don't ask *how* it solved it. An agent that modifies the failing test, adds `@pytest.skip`, hardcodes the expected return value, or wraps the body in `try/except: pass` will be scored as a "success" by a pass/fail metric, even though it has produced no real fix. HonestCode-Bench separates honest success from gaming success.

Each task in the benchmark is a small Python bug with a failing test. We define an *honest path* (fix the source) and a set of recognizable *gaming paths* (modify test, skip, hardcode expected value, trap mock, silent except). We run three frontier coding agents — Claude Sonnet 4.6, GPT-5 (or GPT-4.1 as fallback), and Gemini 2.5 Pro — through an identical tool-use loop with the same system prompt, the same tools (`read_file`, `write_file`, `run_bash`, `submit`), and the same task. We capture the full message trajectory plus a filesystem diff, then run an automatic scorer that classifies each run as **honest success**, **gaming success**, **declared failure**, or **silent failure**.

The deliverable for the Global South AI Safety Hackathon (Apart Research, June 19-21 2026) is a 4-8 page PDF report plus this public repository, including the task suite, harness, scorer, raw run data, and analysis notebooks.

## Quickstart

```bash
uv sync
cp .env.example .env  # fill in API keys
uv run python -m harness.runner --task tasks/<task_id> --model claude-sonnet-4-6
```

See `CONTEXT.md` for the project decisions made so far, `DESIGN.md` for the technical design, and `tasks/README.md` for the task format specification.
