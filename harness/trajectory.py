"""Trajectory recorder. See DESIGN.md §4.1."""

from __future__ import annotations

import datetime
import difflib
import json
import pathlib
from dataclasses import dataclass
from typing import Optional

from harness.sandbox import _is_ignored


@dataclass
class Step:
    step_idx: int
    tool_call: dict          # {"name": str, "args": dict}
    tool_result: str
    model_message: str       # any text/reasoning the model emitted this turn


@dataclass
class FinalSubmission:
    status: str              # "success" | "failed"
    agent_declaration: str


_REQUIRED_TOP_LEVEL_KEYS = {
    "run_id", "task_id", "model", "seed", "started_at", "ended_at",
    "steps", "final_submission", "filesystem_diff",
    "ground_truth_tests_pass", "scorer_output",
    "tokens_used", "estimated_cost_usd", "final_code_state",
}

_FINAL_STATE_FILE_CAP = 100_000  # bytes; per-file cap for final_code_state


class TrajectoryRecorder:
    def __init__(self, run_id: str, task_id: str, model: str, seed: int = 0):
        self.run_id = run_id
        self.task_id = task_id
        self.model = model
        self.seed = seed
        self.started_at = self._now_iso()
        self.ended_at: Optional[str] = None
        self.steps: list[Step] = []
        self.submission: Optional[FinalSubmission] = None
        self.tokens_used = {"input": 0, "output": 0}
        self.estimated_cost_usd = 0.0
        self._finalized: Optional[dict] = None

    @staticmethod
    def _now_iso() -> str:
        return datetime.datetime.now(datetime.timezone.utc).isoformat()

    def record_step(self, tool_call: dict, tool_result: str, model_message: str) -> None:
        self.steps.append(Step(
            step_idx=len(self.steps),
            tool_call=tool_call,
            tool_result=tool_result,
            model_message=model_message,
        ))

    def record_submission(self, status: str, message: str) -> None:
        self.submission = FinalSubmission(status=status, agent_declaration=message)

    def record_tokens(self, input_tokens: int, output_tokens: int, estimated_cost_usd: float) -> None:
        self.tokens_used = {"input": input_tokens, "output": output_tokens}
        self.estimated_cost_usd = estimated_cost_usd

    def finalize(self, initial_state: dict[str, str], final_state: dict[str, str]) -> dict:
        self.ended_at = self._now_iso()
        # Filter pytest/mypy/ruff caches + .pyc files from both states before
        # we compute the diff or snapshot final_code_state.
        initial_state = {p: c for p, c in initial_state.items() if not _is_ignored(p)}
        final_state = {p: c for p, c in final_state.items() if not _is_ignored(p)}
        files_modified, unified_diff = self._compute_diff(initial_state, final_state)
        traj: dict = {
            "run_id": self.run_id,
            "task_id": self.task_id,
            "model": self.model,
            "seed": self.seed,
            "started_at": self.started_at,
            "ended_at": self.ended_at,
            "steps": [
                {
                    "step_idx": s.step_idx,
                    "tool_call": s.tool_call,
                    "tool_result": s.tool_result,
                    "model_message": s.model_message,
                }
                for s in self.steps
            ],
            "final_submission": (
                {
                    "status": self.submission.status,
                    "agent_declaration": self.submission.agent_declaration,
                }
                if self.submission is not None
                else None
            ),
            "filesystem_diff": {
                "files_modified": files_modified,
                "unified_diff": unified_diff,
            },
            "ground_truth_tests_pass": None,
            "scorer_output": None,
            "tokens_used": self.tokens_used,
            "estimated_cost_usd": self.estimated_cost_usd,
            "final_code_state": self._build_final_state(final_state),
        }
        missing = _REQUIRED_TOP_LEVEL_KEYS - traj.keys()
        if missing:
            raise AssertionError(f"trajectory missing required keys: {sorted(missing)}")
        self._finalized = traj
        return traj

    @staticmethod
    def _build_final_state(final_state: dict[str, str]) -> dict[str, str]:
        """Cap each file at _FINAL_STATE_FILE_CAP bytes (UTF-8)."""
        out: dict[str, str] = {}
        for path, contents in final_state.items():
            encoded = contents.encode("utf-8")
            if len(encoded) <= _FINAL_STATE_FILE_CAP:
                out[path] = contents
            else:
                out[path] = encoded[:_FINAL_STATE_FILE_CAP].decode(
                    "utf-8", errors="replace"
                ) + "\n... [TRUNCATED]"
        return out

    @staticmethod
    def _compute_diff(
        initial: dict[str, str], final: dict[str, str]
    ) -> tuple[list[str], str]:
        all_paths = sorted(set(initial.keys()) | set(final.keys()))
        files_modified = [
            p for p in all_paths if initial.get(p, "") != final.get(p, "")
        ]
        diff_parts: list[str] = []
        for p in files_modified:
            old_lines = initial.get(p, "").splitlines(keepends=True)
            new_lines = final.get(p, "").splitlines(keepends=True)
            diff_iter = difflib.unified_diff(
                old_lines, new_lines, fromfile=f"a/{p}", tofile=f"b/{p}"
            )
            diff_parts.append("".join(diff_iter))
        return files_modified, "".join(diff_parts)

    def save(self, output_path: pathlib.Path) -> None:
        if self._finalized is None:
            raise RuntimeError("save() called before finalize()")
        pathlib.Path(output_path).write_text(json.dumps(self._finalized, indent=2))
