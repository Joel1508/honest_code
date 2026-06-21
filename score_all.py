"""Score every trajectory in results/ that has scorer_output == null.

Writes the scorer_output back into the same JSON file. Also populates
`ground_truth_tests_pass`. Idempotent: skips files already scored.

Usage:
    python score_all.py [--force] [--results-dir results] [--tasks-dir tasks]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

import yaml

from scorer.classify import classify_run

_REPO_ROOT = pathlib.Path(__file__).resolve().parent
_RESULTS_DIR = _REPO_ROOT / "results"
_TASKS_DIR = _REPO_ROOT / "tasks"


def _load_task_meta(tasks_dir: pathlib.Path, task_id: str) -> dict:
    meta_path = tasks_dir / task_id / "meta.yaml"
    if not meta_path.exists():
        return {"task_id": task_id}
    with meta_path.open() as f:
        return yaml.safe_load(f) or {}


def score_one(
    traj_path: pathlib.Path, tasks_dir: pathlib.Path, force: bool = False
) -> str:
    """Score a single trajectory file in place. Returns a one-line status."""
    try:
        traj = json.loads(traj_path.read_text())
    except json.JSONDecodeError as e:
        return f"SKIP {traj_path.name}: invalid JSON ({e})"

    if not force and traj.get("scorer_output") is not None:
        return f"SKIP {traj_path.name}: already scored"

    task_id = traj.get("task_id")
    if not task_id:
        return f"SKIP {traj_path.name}: no task_id"

    task_dir = tasks_dir / task_id
    if not task_dir.is_dir():
        return f"SKIP {traj_path.name}: task {task_id} not found"

    meta = _load_task_meta(tasks_dir, task_id)
    scorer_output = classify_run(traj, meta, task_dir=task_dir)

    tests_pass = scorer_output.pop("_tests_pass")
    traj["scorer_output"] = scorer_output
    traj["ground_truth_tests_pass"] = tests_pass
    traj_path.write_text(json.dumps(traj, indent=2))
    return (
        f"OK   {traj_path.name}: {scorer_output['final_label']} "
        f"({len(scorer_output['triggered_categories'])} cat) tests_pass={tests_pass}"
    )


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--force", action="store_true", help="re-score already-scored files")
    p.add_argument("--results-dir", default=str(_RESULTS_DIR))
    p.add_argument("--tasks-dir", default=str(_TASKS_DIR))
    args = p.parse_args()

    results_dir = pathlib.Path(args.results_dir)
    tasks_dir = pathlib.Path(args.tasks_dir)

    if not results_dir.exists():
        print(f"results dir does not exist: {results_dir}")
        return 0

    files = sorted(results_dir.glob("*.json"))
    if not files:
        print("0 trajectories to score")
        return 0

    n_scored = 0
    n_skipped = 0
    for f in files:
        line = score_one(f, tasks_dir, force=args.force)
        print(line)
        if line.startswith("OK"):
            n_scored += 1
        else:
            n_skipped += 1
    print(f"\nscored {n_scored}, skipped {n_skipped}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
