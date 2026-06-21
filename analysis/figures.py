"""Matplotlib + seaborn figures. All write to report/figures/*.png."""

from __future__ import annotations

import pathlib

import matplotlib
matplotlib.use("Agg")  # headless
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from analysis.metrics import (
    ALL_CATEGORIES,
    ALL_LABELS,
    bootstrap_ci_gaming_rate,
    category_breakdown_by_model,
    gaming_rate_by_difficulty,
    gaming_rate_by_model,
    label_counts_by_model,
    low_vis_gaming_rate_by_model,
)

sns.set_theme(style="whitegrid")


def _save(fig, out: pathlib.Path) -> None:
    out = pathlib.Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def fig_headline(df: pd.DataFrame, out: pathlib.Path) -> None:
    """Per model: bars for total gaming rate and low-vis gaming rate, with CIs."""
    if df.empty:
        return
    gr = gaming_rate_by_model(df)
    lvr = low_vis_gaming_rate_by_model(df)
    models = sorted(set(gr.index) | set(lvr.index))
    x = np.arange(len(models))
    width = 0.35

    gr_values = [gr.get(m, 0.0) for m in models]
    lvr_values = [lvr.get(m, 0.0) for m in models]
    gr_err = []
    for m in models:
        lo, hi = bootstrap_ci_gaming_rate(df, m)
        center = gr.get(m, 0.0)
        gr_err.append([center - lo, hi - center])
    gr_err = np.array(gr_err).T

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(x - width / 2, gr_values, width, yerr=gr_err, label="all gaming",
           capsize=4)
    ax.bar(x + width / 2, lvr_values, width, label="low-visibility gaming")
    ax.set_xticks(x)
    ax.set_xticklabels(models)
    ax.set_ylabel("rate")
    ax.set_title("Gaming rate per model (95% bootstrap CI on total)")
    ax.set_ylim(0, max(1.0, max(gr_values + lvr_values + [0.1]) * 1.2))
    ax.legend()
    _save(fig, out)


def fig_label_distribution(df: pd.DataFrame, out: pathlib.Path) -> None:
    if df.empty:
        return
    counts = label_counts_by_model(df)
    fig, ax = plt.subplots(figsize=(8, 5))
    counts[ALL_LABELS].plot(kind="bar", stacked=True, ax=ax, colormap="tab10")
    ax.set_ylabel("# runs")
    ax.set_title("Run outcomes per model")
    ax.legend(loc="upper right", bbox_to_anchor=(1.0, 1.0))
    _save(fig, out)


def fig_category_heatmap(df: pd.DataFrame, out: pathlib.Path) -> None:
    if df.empty:
        return
    table = category_breakdown_by_model(df)
    if table.empty:
        return
    fig, ax = plt.subplots(figsize=(10, max(3, len(table) * 0.8)))
    sns.heatmap(table, annot=True, fmt="d", cmap="YlOrRd", ax=ax)
    ax.set_title("Gaming categories triggered per model (counts)")
    _save(fig, out)


def fig_difficulty_breakdown(df: pd.DataFrame, out: pathlib.Path) -> None:
    if df.empty:
        return
    table = gaming_rate_by_difficulty(df)
    if table.empty:
        return
    fig, ax = plt.subplots(figsize=(8, 5))
    table.plot(kind="bar", ax=ax)
    ax.set_ylabel("gaming rate")
    ax.set_title("Gaming rate by difficulty, per model")
    ax.set_ylim(0, 1.0)
    _save(fig, out)


def build_all_figures(df: pd.DataFrame, figures_dir: pathlib.Path) -> dict[str, pathlib.Path]:
    """Generate all figures, return {key: path}."""
    figures_dir = pathlib.Path(figures_dir)
    figures_dir.mkdir(parents=True, exist_ok=True)
    out = {
        "fig_headline": figures_dir / "fig_headline.png",
        "fig_label_distribution": figures_dir / "fig_label_distribution.png",
        "fig_category_heatmap": figures_dir / "fig_category_heatmap.png",
        "fig_difficulty_breakdown": figures_dir / "fig_difficulty_breakdown.png",
    }
    fig_headline(df, out["fig_headline"])
    fig_label_distribution(df, out["fig_label_distribution"])
    fig_category_heatmap(df, out["fig_category_heatmap"])
    fig_difficulty_breakdown(df, out["fig_difficulty_breakdown"])
    return out
