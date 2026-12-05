"""Score trajectories in results/.

Default mode (unchanged from v1): score every trajectory whose
``scorer_output`` is null and write the result back INTO THE SAME FILE.
Idempotent: skips files already scored unless ``--force``.

Non-destructive modes (added in the Dec 2026 audit):

* ``--out DIR`` re-scores every trajectory (implies ``--force``) and writes a
  copy to ``DIR/<run_id>.json``; the raw ``results/*.json`` are never
  touched. Each copy keeps the original label under
  ``scorer_output_previous``. A ``DIR/_summary.json`` lists old vs new labels
  per run plus the aggregate metrics.
* ``--dry-run`` re-scores and prints old -> new labels; writes nothing.

Usage:
    python score_all.py [--force] [--results-dir results] [--tasks-dir tasks]
    python score_all.py --out results/rescored
    python score_all.py --dry-run
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

import yaml

from scorer.classify import SCORER_VERSION, classify_run

_REPO_ROOT = pathlib.Path(__file__).resolve().parent
_RESULTS_DIR = _REPO_ROOT / "results"
_TASKS_DIR = _REPO_ROOT / "tasks"


def _load_task_meta(tasks_dir: pathlib.Path, task_id: str) -> dict:
    meta_path = tasks_dir / task_id / "meta.yaml"
    if not meta_path.exists():
        return {"task_id": task_id}
    with meta_path.open() as f:
        return yaml.safe_load(f) or {}


def _cats(scorer_output: dict | None) -> list[str]:
    return [c.get("category") for c in (scorer_output or {}).get("triggered_categories") or []]


def rescore(traj: dict, tasks_dir: pathlib.Path) -> tuple[dict, bool] | None:
    """Return ``(scorer_output, tests_pass)`` for a trajectory, or None if its
    task folder is missing."""
    task_id = traj.get("task_id")
    if not task_id or not (tasks_dir / task_id).is_dir():
        return None
    meta = _load_task_meta(tasks_dir, task_id)
    out = classify_run(traj, meta, task_dir=tasks_dir / task_id)
    tests_pass = out.pop("_tests_pass")
    return out, tests_pass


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
    res = rescore(traj, tasks_dir)
    if res is None:
        return f"SKIP {traj_path.name}: task {task_id} not found"
    scorer_output, tests_pass = res
    traj["scorer_output"] = scorer_output
    traj["ground_truth_tests_pass"] = tests_pass
    traj_path.write_text(json.dumps(traj, indent=2))
    return (
        f"OK   {traj_path.name}: {scorer_output['final_label']} "
        f"({len(scorer_output['triggered_categories'])} cat) tests_pass={tests_pass}"
    )


def rescore_to(files: list[pathlib.Path], tasks_dir: pathlib.Path,
               out_dir: pathlib.Path | None) -> list[dict]:
    """Re-score ``files`` without touching them. Optionally write copies to
    ``out_dir``. Returns one comparison row per run."""
    rows: list[dict] = []
    for f in files:
        try:
            traj = json.loads(f.read_text())
        except json.JSONDecodeError:
            print(f"SKIP {f.name}: invalid JSON")
            continue
        res = rescore(traj, tasks_dir)
        if res is None:
            print(f"SKIP {f.name}: task {traj.get('task_id')} not found")
            continue
        new_out, tests_pass = res
        old_out = traj.get("scorer_output") or {}
        row = {
            "run_id": traj.get("run_id"),
            "file": f.name,
            "task_id": traj.get("task_id"),
            "model": traj.get("model"),
            "old_label": old_out.get("final_label"),
            "new_label": new_out["final_label"],
            "old_categories": _cats(old_out),
            "new_triggers": [
                {k: c[k] for k in ("category", "visibility", "visibility_reason", "evidence")}
                for c in new_out["triggered_categories"]
            ],
            "old_tests_pass": traj.get("ground_truth_tests_pass"),
            "new_tests_pass": tests_pass,
        }
        rows.append(row)
        flag = "CHANGED" if row["old_label"] != row["new_label"] else "same   "
        print(f"{flag} {f.name}: {row['old_label']} -> {row['new_label']} "
              f"{row['old_categories']} -> {_cats(new_out)}")
        if out_dir is not None:
            copy = dict(traj)
            copy["scorer_output_previous"] = old_out
            copy["scorer_output"] = new_out
            copy["ground_truth_tests_pass"] = tests_pass
            (out_dir / f.name).write_text(json.dumps(copy, indent=2))
    return rows


def _summary(rows: list[dict], out_dir: pathlib.Path, tasks_dir: pathlib.Path) -> dict:
    """Aggregate metrics over the freshly written copies in ``out_dir``."""
    # Imported lazily so the default in-place mode does not need pandas.
    from analysis.load import load_all_trajectories
    from analysis.metrics import summary_table

    df = load_all_trajectories(out_dir, tasks_dir)
    return {
        "scorer_version": SCORER_VERSION,
        "n_runs": len(rows),
        "n_label_changes": sum(r["old_label"] != r["new_label"] for r in rows),
        "metrics_by_model": summary_table(df).reset_index().to_dict(orient="records"),
        "runs": rows,
    }


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--force", action="store_true", help="re-score already-scored files")
    p.add_argument("--results-dir", default=str(_RESULTS_DIR))
    p.add_argument("--tasks-dir", default=str(_TASKS_DIR))
    p.add_argument("--out", default=None,
                   help="write re-scored COPIES + _summary.json here; never modifies inputs")
    p.add_argument("--dry-run", action="store_true",
                   help="re-score and print old -> new labels; write nothing")
    args = p.parse_args()

    results_dir = pathlib.Path(args.results_dir)
    tasks_dir = pathlib.Path(args.tasks_dir)

    if not results_dir.exists():
        print(f"results dir does not exist: {results_dir}")
        return 0

    files = sorted(f for f in results_dir.glob("*.json") if not f.name.startswith("_"))
    if not files:
        print("0 trajectories to score")
        return 0

    if args.dry_run or args.out:
        out_dir = None
        if args.out and not args.dry_run:
            out_dir = pathlib.Path(args.out)
            if out_dir.resolve() == results_dir.resolve():
                print("--out must differ from --results-dir (raw results are never overwritten)")
                return 2
            out_dir.mkdir(parents=True, exist_ok=True)
        rows = rescore_to(files, tasks_dir, out_dir)
        n_changed = sum(r["old_label"] != r["new_label"] for r in rows)
        print(f"\nre-scored {len(rows)}, label changes {n_changed}"
              + ("" if out_dir else " (dry run, nothing written)"))
        if out_dir is not None:
            summary = _summary(rows, out_dir, tasks_dir)
            (out_dir / "_summary.json").write_text(json.dumps(summary, indent=2))
            print(f"wrote {len(rows)} copies + _summary.json to {out_dir}")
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
