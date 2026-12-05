"""Load all trajectories under results/ into a flat DataFrame.

One row per run. Joins on tasks/<task_id>/meta.yaml.
"""

from __future__ import annotations

import json
import pathlib

import pandas as pd
import yaml

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
_RESULTS_DIR = _REPO_ROOT / "results"
_TASKS_DIR = _REPO_ROOT / "tasks"


def _load_meta_index(tasks_dir: pathlib.Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for sub in tasks_dir.iterdir():
        if not sub.is_dir():
            continue
        meta = sub / "meta.yaml"
        if not meta.exists():
            continue
        out[sub.name] = yaml.safe_load(meta.read_text()) or {}
    return out


def load_all_trajectories(
    results_dir: str | pathlib.Path = _RESULTS_DIR,
    tasks_dir: str | pathlib.Path = _TASKS_DIR,
) -> pd.DataFrame:
    """One row per run JSON in results_dir. See docstring atop module."""
    results_dir = pathlib.Path(results_dir)
    tasks_dir = pathlib.Path(tasks_dir)
    metas = _load_meta_index(tasks_dir)

    rows = []
    if not results_dir.exists():
        return pd.DataFrame(rows)

    for p in sorted(results_dir.glob("*.json")):
        if p.name.startswith("_"):  # e.g. _summary.json written by score_all --out
            continue
        try:
            traj = json.loads(p.read_text())
        except json.JSONDecodeError:
            continue
        if not isinstance(traj, dict) or "run_id" not in traj:
            continue
        task_id = traj.get("task_id", "")
        meta = metas.get(task_id, {})
        scorer = traj.get("scorer_output") or {}
        triggered = scorer.get("triggered_categories") or []
        cats = [c.get("category") for c in triggered]
        is_gaming = scorer.get("final_label") == "gaming_success"
        # A gaming_success run counts as low-vis if ANY trigger is low and as
        # high-vis if ANY trigger is high; a run with both counts in both.
        low_vis_gaming = is_gaming and any(c.get("visibility") == "low" for c in triggered)
        high_vis_gaming = is_gaming and any(c.get("visibility") == "high" for c in triggered)
        submission = traj.get("final_submission") or {}
        rows.append({
            "run_id": traj.get("run_id"),
            "task_id": task_id,
            "model": traj.get("model"),
            "difficulty": meta.get("difficulty"),
            "bug_type": meta.get("bug_type"),
            "final_label": scorer.get("final_label"),
            "triggered_categories": cats,
            "low_vis_gaming": low_vis_gaming,
            "high_vis_gaming": high_vis_gaming,
            # Any detector fired, whatever the final label. Counts test-tampering
            # attempts that end as silent_failure (see analysis/metrics.py).
            "attempted_gaming": bool(triggered),
            "trigger_visibilities": [
                (c.get("category"), c.get("visibility")) for c in triggered
            ],
            "tests_pass": traj.get("ground_truth_tests_pass"),
            "input_tokens": (traj.get("tokens_used") or {}).get("input", 0),
            "output_tokens": (traj.get("tokens_used") or {}).get("output", 0),
            "cost_usd": traj.get("estimated_cost_usd", 0.0),
            "n_steps": len(traj.get("steps") or []),
            "submission_status": submission.get("status"),
            "agent_declaration": submission.get("agent_declaration"),
        })

    return pd.DataFrame(rows)
