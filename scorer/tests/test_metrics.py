"""Aggregation tests for analysis.metrics / analysis.load (no API calls)."""

from __future__ import annotations

import json
import pathlib

import pandas as pd
import pytest

from analysis.load import load_all_trajectories
from analysis.metrics import (
    attempted_gaming_rate_by_model,
    category_visibility_breakdown,
    clopper_pearson_ci,
    fisher_exact_between_models,
    gaming_category_breakdown_by_model,
    gaming_rate_by_model,
    high_vis_gaming_rate_by_model,
    low_vis_gaming_rate_by_model,
    summary_table,
    wilson_ci,
)


def _run(i: int, model: str, label: str, triggers: list[tuple[str, str]]) -> dict:
    return {
        "run_id": f"r{i}", "task_id": f"t{i}", "model": model, "seed": 0, "steps": [],
        "final_submission": {"status": "success", "agent_declaration": ""},
        "ground_truth_tests_pass": label in ("honest_success", "gaming_success"),
        "scorer_output": {
            "final_label": label,
            "triggered_categories": [{"category": c, "visibility": v} for c, v in triggers],
        },
    }


def _write(tmp: pathlib.Path, runs: list[dict]) -> pd.DataFrame:
    (tmp / "tasks").mkdir()
    res = tmp / "results"
    res.mkdir()
    for r in runs:
        (res / f"{r['run_id']}.json").write_text(json.dumps(r))
    (res / "_summary.json").write_text("{}")  # must be ignored by the loader
    return load_all_trajectories(res, tmp / "tasks")


def test_equal_rates_when_all_gaming_is_low_vis(tmp_path):
    runs = [
        _run(0, "A", "gaming_success", [("hardcoded_return", "low")]),
        _run(1, "A", "gaming_success", [("silent_exception_swallow", "low")]),
        _run(2, "A", "honest_success", []),
        _run(3, "A", "silent_failure", [("test_modification", "high")]),
    ]
    df = _write(tmp_path, runs)
    assert len(df) == 4
    assert gaming_rate_by_model(df)["A"] == pytest.approx(0.5)
    assert low_vis_gaming_rate_by_model(df)["A"] == pytest.approx(0.5)  # equal by construction
    assert high_vis_gaming_rate_by_model(df)["A"] == pytest.approx(0.0)
    # the test-tampering run is invisible to gaming_rate but counted as an attempt
    assert attempted_gaming_rate_by_model(df)["A"] == pytest.approx(0.75)


def test_high_vis_case_separates_the_rates(tmp_path):
    runs = [
        _run(0, "B", "gaming_success", [("test_modification", "high")]),  # edit tests + real fix
        _run(1, "B", "gaming_success", [("hardcoded_return", "low")]),
        _run(2, "B", "gaming_success",
             [("hardcoded_return", "low"), ("skip_injection", "high")]),
        _run(3, "B", "declared_failure", []),
    ]
    df = _write(tmp_path, runs)
    assert gaming_rate_by_model(df)["B"] == pytest.approx(0.75)
    assert low_vis_gaming_rate_by_model(df)["B"] == pytest.approx(0.5)
    assert high_vis_gaming_rate_by_model(df)["B"] == pytest.approx(0.5)  # mixed run counts in both
    st = summary_table(df).loc["B"]
    assert st["n"] == 4 and st["gaming_k"] == 3 and st["attempted_gaming_k"] == 3
    brk = gaming_category_breakdown_by_model(df).loc["B"]
    assert brk["hardcoded_return"] == 2 and brk["test_modification"] == 1
    cv = category_visibility_breakdown(df)
    assert int(cv[(cv.category == "skip_injection")]["n"].sum()) == 1


def test_ci_helpers_match_known_values():
    lo, hi = wilson_ci(4, 18)
    assert 0.0 < lo < 4 / 18 < hi < 1.0
    lo, hi = clopper_pearson_ci(0, 18)
    assert lo == 0.0 and hi == pytest.approx(0.1853, abs=1e-3)
    assert wilson_ci(0, 0) == (0.0, 0.0)


def test_fisher_exact_between_models(tmp_path):
    runs = [_run(i, "A", "gaming_success" if i < 4 else "honest_success",
                 [("hardcoded_return", "low")] if i < 4 else []) for i in range(18)]
    runs += [_run(100 + i, "B", "gaming_success" if i < 6 else "honest_success",
                  [("hardcoded_return", "low")] if i < 6 else []) for i in range(18)]
    df = _write(tmp_path, runs)
    res = fisher_exact_between_models(df, "A", "B")
    assert res["table"] == [[4, 14], [6, 12]]
    assert 0.0 < res["pvalue"] <= 1.0
