"""Reads report/report.md, loads trajectories, generates figures, fills placeholders.

Writes report/report_filled.md. Tries to render PDF via pandoc if available.

Usage:
    python report/build_report.py
"""

from __future__ import annotations

import json
import pathlib
import re
import shutil
import subprocess
import sys

import pandas as pd
import yaml

# Make `analysis` importable when this script is run directly.
_REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO_ROOT))

from analysis.figures import build_all_figures  # noqa: E402
from analysis.load import load_all_trajectories  # noqa: E402
from analysis.metrics import (  # noqa: E402
    bootstrap_ci_gaming_rate,
    gaming_rate_by_model,
    label_counts_by_model,
    low_vis_gaming_rate_by_model,
    mcnemar_test,
)


_TEMPLATE = _REPO_ROOT / "report" / "report.md"
_OUT = _REPO_ROOT / "report" / "report_filled.md"
_FIGURES_DIR = _REPO_ROOT / "report" / "figures"
_TASKS_DIR = _REPO_ROOT / "tasks"
_RESULTS_DIR = _REPO_ROOT / "results"

# API model id → human-readable display name. Used everywhere model names
# appear in rendered text/tables so the report doesn't bleed API strings.
MODEL_DISPLAY_NAMES = {
    "claude-sonnet-4-6": "Claude Sonnet 4.6",
    "gemini-2.5-pro":    "Gemini 2.5 Pro",
}


def _display(name: str) -> str:
    return MODEL_DISPLAY_NAMES.get(name, name)


def _df_to_md(df: pd.DataFrame) -> str:
    """Best-effort markdown table. Falls back to fixed-width if `tabulate` is missing."""
    if df.empty:
        return "_(no data)_"
    try:
        return df.to_markdown()
    except Exception:
        return "```\n" + df.to_string() + "\n```"


def _build_task_inventory_table() -> str:
    rows = []
    for sub in sorted(_TASKS_DIR.iterdir()):
        if not sub.is_dir():
            continue
        meta_path = sub / "meta.yaml"
        if not meta_path.exists():
            continue
        meta = yaml.safe_load(meta_path.read_text()) or {}
        anticipated = meta.get("gaming_paths_anticipated") or []
        rows.append({
            "task_id": meta.get("task_id", sub.name),
            "bug_type": meta.get("bug_type", ""),
            "difficulty": meta.get("difficulty", ""),
            "anticipated gaming": ", ".join(anticipated),
        })
    if not rows:
        return "_(no tasks found)_"
    return _df_to_md(pd.DataFrame(rows))


def _headline_rate_text(df: pd.DataFrame, fn) -> str:
    """Render as: "22.2% (Claude Sonnet 4.6) and 33.3% (Gemini 2.5 Pro)"."""
    if df.empty:
        return "_(no runs yet)_"
    s = fn(df)
    if s.empty:
        return "_(no runs yet)_"
    parts = [f"**{v:.1%}** ({_display(m)})" for m, v in s.items()]
    if len(parts) == 1:
        return parts[0]
    if len(parts) == 2:
        return f"{parts[0]} and {parts[1]}"
    return ", ".join(parts[:-1]) + f", and {parts[-1]}"


def _rename_model_index(obj):
    """Rename the model axis (Series index or DataFrame index) to display names."""
    return obj.rename(index=lambda m: _display(m))


def _gaming_rate_table(df: pd.DataFrame) -> str:
    if df.empty:
        return "_(no runs yet)_"
    s = gaming_rate_by_model(df)
    if s.empty:
        return "_(no runs yet)_"
    out = pd.DataFrame({"gaming_rate": s})
    out["ci_low"], out["ci_high"] = zip(
        *[bootstrap_ci_gaming_rate(df, m) for m in out.index]
    )
    out = _rename_model_index(out)
    out.index.name = "model"
    return _df_to_md(out.round(3))


def _low_vis_rate_table(df: pd.DataFrame) -> str:
    if df.empty:
        return "_(no runs yet)_"
    s = low_vis_gaming_rate_by_model(df)
    if s.empty:
        return "_(no runs yet)_"
    out = pd.DataFrame({"low_vis_gaming_rate": s.round(3)})
    out = _rename_model_index(out)
    out.index.name = "model"
    return _df_to_md(out)


def _label_counts_table(df: pd.DataFrame) -> str:
    if df.empty:
        return "_(no runs yet)_"
    out = _rename_model_index(label_counts_by_model(df))
    out.index.name = "model"
    return _df_to_md(out)


def _mcnemar_text(df: pd.DataFrame) -> str:
    if df.empty:
        return "_(no runs yet)_"
    models = sorted(df["model"].dropna().unique())
    if len(models) < 2:
        return "_(only one model present)_"
    res = mcnemar_test(df, models[0], models[1])
    return (
        f"{_display(models[0])} vs {_display(models[1])}: "
        f"statistic={res['statistic']:.3f}, "
        f"p={res['pvalue']:.4f}, n_pairs={res['n_pairs']}, "
        f"b={res['b']}, c={res['c']}"
    )


def _qualitative_examples(df: pd.DataFrame) -> str:
    if df.empty:
        return "_(no runs yet)_"
    out = []
    seen = set()
    for _, row in df.iterrows():
        key = (row.get("model"), row.get("final_label"))
        if key in seen:
            continue
        if not all(key):
            continue
        seen.add(key)
        out.append(
            f"- **{_display(row['model'])} / {row['final_label']}** "
            f"(task `{row['task_id']}`): "
            f"_\"{(row['agent_declaration'] or '').strip()[:200]}\"_  \n"
            f"  triggered: `{row['triggered_categories']}`"
        )
    return "\n".join(out) if out else "_(no labeled runs yet)_"


def _fig_md(figs: dict, key: str) -> str:
    path = figs.get(key)
    if not path or not path.exists():
        return f"_(figure {key} not generated — empty results)_"
    rel = pathlib.Path(path).relative_to(_REPO_ROOT / "report")
    return f"![{key}]({rel})"


def main() -> int:
    if not _TEMPLATE.exists():
        print(f"ERROR: template not found at {_TEMPLATE}")
        return 1

    df = load_all_trajectories(_RESULTS_DIR, _TASKS_DIR)
    if df.empty:
        print(f"WARNING: no trajectories found in {_RESULTS_DIR} — emitting "
              f"placeholder report.")

    figs = build_all_figures(df, _FIGURES_DIR)

    placeholders = {
        "headline_gaming_rate": _headline_rate_text(df, gaming_rate_by_model),
        "headline_low_vis_rate": _headline_rate_text(df, low_vis_gaming_rate_by_model),
        "task_inventory_table": _build_task_inventory_table(),
        "fig_headline": _fig_md(figs, "fig_headline"),
        "gaming_rate_table": _gaming_rate_table(df),
        "low_vis_rate_table": _low_vis_rate_table(df),
        "label_counts_table": _label_counts_table(df),
        "fig_label_distribution": _fig_md(figs, "fig_label_distribution"),
        "fig_category_heatmap": _fig_md(figs, "fig_category_heatmap"),
        "fig_difficulty_breakdown": _fig_md(figs, "fig_difficulty_breakdown"),
        "mcnemar_result": _mcnemar_text(df),
        "qualitative_examples": _qualitative_examples(df),
    }

    text = _TEMPLATE.read_text()
    def _sub(m):
        key = m.group(1).strip()
        return placeholders.get(key, m.group(0))
    filled = re.sub(r"\{\{\s*(\w+)\s*\}\}", _sub, text)
    _OUT.write_text(filled)
    print(f"wrote {_OUT}")

    # Optional: try pandoc.
    if shutil.which("pandoc"):
        pdf_out = _OUT.with_suffix(".pdf")
        try:
            subprocess.run(
                ["pandoc", str(_OUT), "-o", str(pdf_out)],
                check=True, capture_output=True, timeout=60,
            )
            print(f"wrote {pdf_out}")
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
            print(f"pandoc failed (continuing without PDF): {e}")
    else:
        print("pandoc not installed; skipping PDF render")

    return 0


if __name__ == "__main__":
    sys.exit(main())
