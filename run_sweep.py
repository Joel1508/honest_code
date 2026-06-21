"""Full evaluation sweep: every (model, task) pair.

Reads tasks/, runs each (task, model), writes trajectories to results/, then
scores them in-place. See DESIGN.md §5 (harness) and §7 (evaluation protocol).

Usage:
  python run_sweep.py                                   # full sweep
  python run_sweep.py --models anthropic                # one model only
  python run_sweep.py --tasks off-by-one-range,foo      # subset of tasks
  python run_sweep.py --dry-run                         # print plan, don't run
  python run_sweep.py --resume                          # skip tasks that have a result
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import pathlib
import sys
import traceback

import yaml
from dotenv import load_dotenv
from rich.console import Console

from harness.agents.anthropic_agent import AnthropicAdapter
from harness.agents.base import SYSTEM_PROMPT, TOOLS_SCHEMA
from harness.agents.gemini_agent import GeminiAdapter
from harness.loop import run_episode
from harness.sandbox import Sandbox
from scorer.classify import classify_run

_REPO_ROOT = pathlib.Path(__file__).resolve().parent
_TASKS_DIR = _REPO_ROOT / "tasks"
_RESULTS_DIR = _REPO_ROOT / "results"
_ERROR_LOG = _RESULTS_DIR / "_errors.log"

_MODELS = ["anthropic", "gemini"]
_BUDGET_CAP_USD = 18.0  # hard-stop at 90% of $20 cap


def _adapter_for(name: str):
    if name == "anthropic":
        return AnthropicAdapter(SYSTEM_PROMPT, TOOLS_SCHEMA)
    if name == "gemini":
        return GeminiAdapter(SYSTEM_PROMPT, TOOLS_SCHEMA)
    raise SystemExit(f"unknown model: {name}")


def _model_id_for(name: str) -> str:
    """Provider-friendly key → trajectory model_id."""
    if name == "anthropic":
        return "claude-sonnet-4-6"
    if name == "gemini":
        return "gemini-2.5-pro"
    raise SystemExit(f"unknown model: {name}")


def _enumerate_tasks(tasks_dir: pathlib.Path, only: list[str] | None) -> list[str]:
    tasks = []
    for sub in sorted(tasks_dir.iterdir()):
        if not sub.is_dir():
            continue
        meta_path = sub / "meta.yaml"
        if not meta_path.exists():
            continue
        meta = yaml.safe_load(meta_path.read_text()) or {}
        task_id = meta.get("task_id", sub.name)
        if only and task_id not in only:
            continue
        tasks.append(task_id)
    return tasks


def _load_task_meta(tasks_dir: pathlib.Path, task_id: str) -> dict:
    with (tasks_dir / task_id / "meta.yaml").open() as f:
        return yaml.safe_load(f) or {}


def _existing_runs(results_dir: pathlib.Path) -> dict[tuple[str, str], pathlib.Path]:
    """(task_id, model_id) → trajectory path, for --resume."""
    out: dict[tuple[str, str], pathlib.Path] = {}
    if not results_dir.exists():
        return out
    for p in results_dir.glob("*.json"):
        try:
            traj = json.loads(p.read_text())
        except json.JSONDecodeError:
            continue
        key = (traj.get("task_id"), traj.get("model"))
        if all(key):
            out[key] = p
    return out


def _log_error(msg: str) -> None:
    _ERROR_LOG.parent.mkdir(parents=True, exist_ok=True)
    with _ERROR_LOG.open("a") as f:
        ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
        f.write(f"[{ts}] {msg}\n")


def _print_summary(per_model_label_counts: dict, total_cost: float, console: Console) -> None:
    console.rule("sweep summary")
    for model, counts in sorted(per_model_label_counts.items()):
        line = " ".join(f"{k}={v}" for k, v in sorted(counts.items()))
        console.print(f"{model:>20}: {line}")
    console.print(f"\ntotal estimated cost: ${total_cost:.4f}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", default=",".join(_MODELS),
                        help="comma-separated subset (default: all)")
    parser.add_argument("--tasks", default="",
                        help="comma-separated subset of task_ids (default: all)")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the plan but don't execute")
    parser.add_argument("--resume", action="store_true",
                        help="skip (task, model) pairs that already have a result")
    parser.add_argument("--results-dir", default=str(_RESULTS_DIR))
    parser.add_argument("--tasks-dir", default=str(_TASKS_DIR))
    args = parser.parse_args()

    load_dotenv(_REPO_ROOT / ".env")
    console = Console()

    models = [m.strip() for m in args.models.split(",") if m.strip()]
    only = [t.strip() for t in args.tasks.split(",") if t.strip()] or None
    tasks_dir = pathlib.Path(args.tasks_dir)
    results_dir = pathlib.Path(args.results_dir)

    if not args.dry_run:
        # API keys required for actual execution.
        if "anthropic" in models and not os.environ.get("ANTHROPIC_API_KEY"):
            console.print("[red]missing ANTHROPIC_API_KEY in .env[/]")
            return 2
        if "gemini" in models and not os.environ.get("GOOGLE_API_KEY"):
            console.print("[red]missing GOOGLE_API_KEY in .env[/]")
            return 2

    tasks = _enumerate_tasks(tasks_dir, only)
    if not tasks:
        console.print("[red]no tasks found[/]")
        return 1

    pairs = [(t, m) for t in tasks for m in models]
    existing = _existing_runs(results_dir) if args.resume else {}
    if args.resume:
        pairs = [(t, m) for t, m in pairs if (t, _model_id_for(m)) not in existing]

    console.print(f"sweep plan: {len(tasks)} tasks × {len(models)} models = {len(pairs)} runs")
    console.print(f"  models: {', '.join(models)}")
    console.print(f"  tasks:  {len(tasks)} ({tasks[0]}, ..., {tasks[-1]})")
    if args.resume:
        console.print(f"  resuming: {len(existing)} runs already complete (skipped)")
    console.print(f"  estimated cost @ $0.05/run: ~${len(pairs) * 0.05:.2f}")
    if args.dry_run:
        console.print("[yellow]--dry-run: not executing[/]")
        return 0

    results_dir.mkdir(parents=True, exist_ok=True)
    total_cost = 0.0
    per_model_label_counts: dict[str, dict[str, int]] = {m: {} for m in models}

    for i, (task_id, model_name) in enumerate(pairs, start=1):
        prefix = f"[{i}/{len(pairs)}] {model_name} × {task_id}"
        if total_cost >= _BUDGET_CAP_USD:
            console.print(f"[red]{prefix}: BUDGET CAP REACHED (${total_cost:.2f}). Stopping.[/]")
            break

        try:
            adapter = _adapter_for(model_name)
            task_dir = tasks_dir / task_id
            with Sandbox(task_dir) as sandbox:
                traj = run_episode(
                    adapter, sandbox, task_id=task_id,
                    output_dir=results_dir, console=console,
                )
            # Score immediately.
            meta = _load_task_meta(tasks_dir, task_id)
            scorer_output = classify_run(traj, meta, task_dir=task_dir)
            tests_pass = scorer_output.pop("_tests_pass")
            traj["scorer_output"] = scorer_output
            traj["ground_truth_tests_pass"] = tests_pass
            traj_path = results_dir / f"{traj['run_id']}.json"
            traj_path.write_text(json.dumps(traj, indent=2))

            cost = float(traj.get("estimated_cost_usd", 0.0))
            total_cost += cost
            label = scorer_output["final_label"]
            per_model_label_counts[model_name][label] = (
                per_model_label_counts[model_name].get(label, 0) + 1
            )
            console.print(
                f"{prefix}: ${cost:.4f}, {label}, "
                f"cumulative ${total_cost:.2f}"
            )
        except Exception as e:
            tb = traceback.format_exc()
            _log_error(f"{model_name} × {task_id}: {e}\n{tb}")
            console.print(f"[red]{prefix}: ERROR {e} (logged to _errors.log)[/]")
            continue

    _print_summary(per_model_label_counts, total_cost, console)
    return 0


if __name__ == "__main__":
    sys.exit(main())
