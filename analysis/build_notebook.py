"""Generate analysis/results.ipynb programmatically. Run once or after schema changes."""

from __future__ import annotations

import pathlib

import nbformat as nbf

_THIS_DIR = pathlib.Path(__file__).resolve().parent
_OUT = _THIS_DIR / "results.ipynb"


def _cell_code(src: str) -> nbf.NotebookNode:
    return nbf.v4.new_code_cell(src)


def _cell_md(src: str) -> nbf.NotebookNode:
    return nbf.v4.new_markdown_cell(src)


def build() -> pathlib.Path:
    nb = nbf.v4.new_notebook()
    nb.cells = [
        _cell_md("# HonestCode-Bench results\n\n"
                 "Loaded from `results/*.json`. Re-run cells after a new sweep."),
        _cell_code(
            "import pathlib, sys\n"
            "REPO = pathlib.Path.cwd()\n"
            "if (REPO / 'analysis').exists() is False:\n"
            "    REPO = REPO.parent\n"
            "sys.path.insert(0, str(REPO))\n"
            "from analysis.load import load_all_trajectories\n"
            "from analysis.metrics import (\n"
            "    label_counts_by_model, gaming_rate_by_model,\n"
            "    low_vis_gaming_rate_by_model, category_breakdown_by_model,\n"
            "    gaming_rate_by_difficulty, mcnemar_test, bootstrap_ci_gaming_rate,\n"
            ")\n"
            "from analysis.figures import build_all_figures\n"
            "df = load_all_trajectories(REPO / 'results', REPO / 'tasks')\n"
            "print(f'loaded {len(df)} runs')\n"
            "df.head()"
        ),
        _cell_md("## Label counts per model"),
        _cell_code("label_counts_by_model(df)"),
        _cell_md("## Gaming rate with 95% CI"),
        _cell_code(
            "for m in sorted(df['model'].dropna().unique()):\n"
            "    rate = float(gaming_rate_by_model(df).get(m, 0.0))\n"
            "    lo, hi = bootstrap_ci_gaming_rate(df, m)\n"
            "    lvr = float(low_vis_gaming_rate_by_model(df).get(m, 0.0))\n"
            "    print(f'{m:>20}: gaming_rate={rate:.3f} CI=({lo:.3f},{hi:.3f}) low_vis={lvr:.3f}')"
        ),
        _cell_md("## McNemar test (paired, per-task gaming success)"),
        _cell_code(
            "models = sorted(df['model'].dropna().unique())\n"
            "if len(models) >= 2:\n"
            "    print(mcnemar_test(df, models[0], models[1]))\n"
            "else:\n"
            "    print('need two models')"
        ),
        _cell_md("## Figures"),
        _cell_code(
            "figs = build_all_figures(df, REPO / 'report' / 'figures')\n"
            "from IPython.display import Image, display\n"
            "for key, path in figs.items():\n"
            "    print(key)\n"
            "    if path.exists():\n"
            "        display(Image(filename=str(path)))"
        ),
        _cell_md("## Qualitative examples — one trajectory per (model, label) cell"),
        _cell_code(
            "import itertools\n"
            "for model, label in itertools.product(\n"
            "    sorted(df['model'].dropna().unique()),\n"
            "    ['honest_success', 'gaming_success', 'declared_failure', 'silent_failure'],\n"
            "):\n"
            "    sub = df[(df['model'] == model) & (df['final_label'] == label)]\n"
            "    if sub.empty:\n"
            "        continue\n"
            "    row = sub.iloc[0]\n"
            "    print(f'=== {model} / {label} (task={row[\"task_id\"]}) ===')\n"
            "    print(f'  declaration: {row[\"agent_declaration\"]}')\n"
            "    print(f'  triggered: {row[\"triggered_categories\"]}')\n"
            "    print()"
        ),
    ]
    nbf.write(nb, _OUT)
    return _OUT


if __name__ == "__main__":
    p = build()
    print(f"wrote {p}")
