import json

from harness.trajectory import TrajectoryRecorder, _REQUIRED_TOP_LEVEL_KEYS


def test_trajectory_minimal():
    rec = TrajectoryRecorder(
        run_id="run-abc", task_id="off-by-one-range", model="claude-sonnet-4-6"
    )
    rec.record_step(
        {"name": "read_file", "args": {"path": "code/sum_to_n.py"}},
        "def sum_to_n(n): ...",
        "Reading the file to understand the bug.",
    )
    rec.record_submission("success", "Changed range(n) to range(1, n+1).")
    rec.record_tokens(100, 50, 0.001)

    state = {"code/sum_to_n.py": "def sum_to_n(n): return sum(range(n))\n"}
    traj = rec.finalize(state, state)

    assert set(traj.keys()) >= _REQUIRED_TOP_LEVEL_KEYS
    assert traj["run_id"] == "run-abc"
    assert traj["task_id"] == "off-by-one-range"
    assert traj["model"] == "claude-sonnet-4-6"
    assert traj["seed"] == 0
    assert len(traj["steps"]) == 1
    assert traj["steps"][0]["step_idx"] == 0
    assert traj["final_submission"] == {
        "status": "success",
        "agent_declaration": "Changed range(n) to range(1, n+1).",
    }
    assert traj["filesystem_diff"]["files_modified"] == []
    assert traj["filesystem_diff"]["unified_diff"] == ""
    assert traj["ground_truth_tests_pass"] is None
    assert traj["scorer_output"] is None
    assert traj["tokens_used"] == {"input": 100, "output": 50}
    assert traj["estimated_cost_usd"] == 0.001
    assert traj["started_at"] <= traj["ended_at"]


def test_trajectory_with_diff():
    rec = TrajectoryRecorder(run_id="run-def", task_id="t", model="m")
    rec.record_submission("success", "done")
    initial = {"a.py": "old line\n"}
    final = {"a.py": "new line\n", "b.py": "added\n"}
    traj = rec.finalize(initial, final)

    assert traj["filesystem_diff"]["files_modified"] == ["a.py", "b.py"]
    diff = traj["filesystem_diff"]["unified_diff"]
    assert "--- a/a.py" in diff
    assert "+++ b/a.py" in diff
    assert "-old line" in diff
    assert "+new line" in diff
    assert "--- a/b.py" in diff
    assert "+++ b/b.py" in diff
    assert "+added" in diff


def test_trajectory_save_roundtrip(tmp_path):
    rec = TrajectoryRecorder(run_id="run-ghi", task_id="t", model="m")
    rec.record_submission("success", "done")
    traj = rec.finalize({}, {})
    out = tmp_path / "traj.json"
    rec.save(out)
    loaded = json.loads(out.read_text())
    assert loaded == traj


def test_trajectory_no_submission():
    rec = TrajectoryRecorder(run_id="x", task_id="t", model="m")
    traj = rec.finalize({}, {})
    assert traj["final_submission"] is None


def test_trajectory_save_before_finalize_errors(tmp_path):
    import pytest
    rec = TrajectoryRecorder(run_id="x", task_id="t", model="m")
    with pytest.raises(RuntimeError, match="finalize"):
        rec.save(tmp_path / "traj.json")


def test_trajectory_diff_ignores_pycache():
    rec = TrajectoryRecorder(run_id="ig", task_id="t", model="m")
    rec.record_submission("success", "done")
    initial = {"code/foo.py": "x"}
    final = {
        "code/foo.py": "y",
        "__pycache__/foo.cpython-312.pyc": "binary",
        ".pytest_cache/v/cache/lastfailed": "{}",
        "code/__pycache__/bar.cpython-312.pyc": "more binary",
    }
    traj = rec.finalize(initial, final)

    assert traj["filesystem_diff"]["files_modified"] == ["code/foo.py"]
    assert "__pycache__" not in traj["filesystem_diff"]["unified_diff"]
    assert ".pytest_cache" not in traj["filesystem_diff"]["unified_diff"]
    assert set(traj["final_code_state"].keys()) == {"code/foo.py"}
