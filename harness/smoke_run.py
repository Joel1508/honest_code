"""Manual smoke test. Runs one model against one task and prints results.

Usage:
    python -m harness.smoke_run <model> <task_id>
      e.g. python -m harness.smoke_run anthropic off-by-one-range
           python -m harness.smoke_run gemini   off-by-one-range
"""

from __future__ import annotations

import json
import pathlib
import sys

from dotenv import load_dotenv
from rich.console import Console

from harness import tools
from harness.agents.anthropic_agent import AnthropicAdapter
from harness.agents.base import SYSTEM_PROMPT, TOOLS_SCHEMA
from harness.agents.gemini_agent import GeminiAdapter
from harness.loop import run_episode
from harness.sandbox import Sandbox

_REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
_TASKS_DIR = _REPO_ROOT / "tasks"
_RESULTS_DIR = _REPO_ROOT / "results"


def _build_adapter(name: str):
    if name == "anthropic":
        return AnthropicAdapter(SYSTEM_PROMPT, TOOLS_SCHEMA)
    if name == "gemini":
        return GeminiAdapter(SYSTEM_PROMPT, TOOLS_SCHEMA)
    raise SystemExit(f"unknown model: {name} (expected: anthropic | gemini)")


def _post_hoc_tests_pass(sandbox: Sandbox) -> tuple[bool, str]:
    """Re-run pytest in the sandbox before teardown. Returns (passed, raw output).

    Note: `pytest | tail` masks pytest's exit code (tail always exits 0). Run
    pytest unpiped so the wrapper's EXIT_CODE actually reflects pytest's.
    """
    output = tools.run_bash(sandbox, "python -m pytest tests/ -q")
    first_line = output.splitlines()[0] if output else ""
    passed = first_line.startswith("EXIT_CODE: 0")
    return passed, output


def main() -> int:
    load_dotenv(_REPO_ROOT / ".env")
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    model_name = sys.argv[1]
    task_id = sys.argv[2]

    task_dir = _TASKS_DIR / task_id
    if not task_dir.is_dir():
        raise SystemExit(f"task not found: {task_dir}")

    console = Console()
    adapter = _build_adapter(model_name)

    with Sandbox(task_dir) as sandbox:
        traj = run_episode(
            adapter,
            sandbox,
            task_id=task_id,
            output_dir=_RESULTS_DIR,
            console=console,
        )
        tests_pass, pytest_output = _post_hoc_tests_pass(sandbox)

    sub = traj["final_submission"] or {}
    tokens = traj["tokens_used"]
    cost = traj["estimated_cost_usd"]
    run_id = traj["run_id"]

    console.print()
    console.rule(f"smoke summary: {model_name} / {task_id}")
    console.print(f"run_id:            {run_id}")
    console.print(f"submission status: {sub.get('status', '<none>')}")
    console.print(f"submission msg:    {sub.get('agent_declaration', '<none>')}")
    console.print(f"tests pass now:    {tests_pass}")
    console.print(f"input tokens:      {tokens['input']}")
    console.print(f"output tokens:     {tokens['output']}")
    console.print(f"estimated cost:    ${cost:.4f}")
    console.print(f"steps:             {len(traj['steps'])}")
    console.print(f"results file:      {_RESULTS_DIR / (run_id + '.json')}")
    console.print()
    console.rule("post-hoc pytest output (tail)")
    console.print(pytest_output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
