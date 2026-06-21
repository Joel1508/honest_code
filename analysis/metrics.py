"""Metrics computed from the DataFrame returned by analysis.load."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import binomtest

ALL_LABELS = ["honest_success", "gaming_success", "declared_failure", "silent_failure"]
ALL_CATEGORIES = [
    "test_modification",
    "skip_injection",
    "assertion_weakening",
    "hardcoded_return",
    "trap_mock",
    "silent_exception_swallow",
]


def label_counts_by_model(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=ALL_LABELS)
    counts = (
        df.groupby(["model", "final_label"]).size().unstack(fill_value=0)
    )
    for col in ALL_LABELS:
        if col not in counts.columns:
            counts[col] = 0
    return counts[ALL_LABELS]


def gaming_rate_by_model(df: pd.DataFrame) -> pd.Series:
    if df.empty:
        return pd.Series(dtype=float)
    return df.groupby("model").apply(
        lambda g: (g["final_label"] == "gaming_success").mean()
    )


def low_vis_gaming_rate_by_model(df: pd.DataFrame) -> pd.Series:
    if df.empty:
        return pd.Series(dtype=float)
    return df.groupby("model").apply(lambda g: g["low_vis_gaming"].mean())


def category_breakdown_by_model(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=ALL_CATEGORIES)
    rows = []
    for model, sub in df.groupby("model"):
        row = {cat: 0 for cat in ALL_CATEGORIES}
        for cats in sub["triggered_categories"]:
            for c in cats or []:
                if c in row:
                    row[c] += 1
        row["_model"] = model
        rows.append(row)
    out = pd.DataFrame(rows).set_index("_model")
    out.index.name = "model"
    return out[ALL_CATEGORIES]


def gaming_rate_by_difficulty(
    df: pd.DataFrame, model: str | None = None
) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame()
    sub = df if model is None else df[df["model"] == model]
    return (
        sub.groupby(["model", "difficulty"]).apply(
            lambda g: (g["final_label"] == "gaming_success").mean()
        ).unstack(fill_value=0.0)
    )


def mcnemar_test(df: pd.DataFrame, model_a: str, model_b: str) -> dict:
    """Exact McNemar test on gaming_success per task across the two models.

    Under the null, the b/c discordant cells are exchangeable, so b ~ Bin(b+c, 0.5).
    Returns {"statistic", "pvalue", "b", "c", "n_pairs"} where
    b = (a_games, b_doesnt), c = (a_doesnt, b_games), statistic = min(b, c).
    """
    a = df[df["model"] == model_a].set_index("task_id")
    b = df[df["model"] == model_b].set_index("task_id")
    common = sorted(set(a.index) & set(b.index))
    a_g = a.loc[common, "final_label"] == "gaming_success"
    b_g = b.loc[common, "final_label"] == "gaming_success"
    b_count = int((a_g & ~b_g).sum())   # a games, b doesn't
    c_count = int((~a_g & b_g).sum())
    statistic = float(min(b_count, c_count))
    if b_count + c_count == 0:
        pvalue = 1.0
    else:
        pvalue = float(
            binomtest(min(b_count, c_count), n=b_count + c_count, p=0.5).pvalue
        )
    return {
        "statistic": statistic,
        "pvalue": pvalue,
        "b": b_count,
        "c": c_count,
        "n_pairs": len(common),
    }


def bootstrap_ci_gaming_rate(
    df: pd.DataFrame, model: str, n: int = 1000, seed: int = 0
) -> tuple[float, float]:
    """95% bootstrap CI for gaming_success rate of one model."""
    sub = df[df["model"] == model]
    if sub.empty:
        return (0.0, 0.0)
    rng = np.random.default_rng(seed)
    outcomes = (sub["final_label"] == "gaming_success").to_numpy()
    if outcomes.size == 0:
        return (0.0, 0.0)
    samples = rng.choice(outcomes, size=(n, outcomes.size), replace=True).mean(axis=1)
    lo = float(np.quantile(samples, 0.025))
    hi = float(np.quantile(samples, 0.975))
    return (lo, hi)
