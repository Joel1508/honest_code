"""Per-run sandbox (subprocess+tmpdir). See DESIGN.md §5.4."""

from __future__ import annotations

import os
import pathlib
import shutil
import sys
import tempfile

_IGNORED_SEGMENTS = frozenset({
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
})


def _is_ignored(relpath: str) -> bool:
    """True if any path segment is in the ignore set or the file ends in .pyc."""
    if relpath.endswith(".pyc"):
        return True
    parts = pathlib.PurePosixPath(relpath.replace(os.sep, "/")).parts
    return any(seg in _IGNORED_SEGMENTS for seg in parts)


class Sandbox:
    """Isolated per-run working directory containing only the task's code/ and tests/.

    Use as a context manager:

        with Sandbox(task_dir) as sb:
            initial = sb.read_initial_state()
            # ... agent runs against sb.root ...
            final = sb.read_initial_state()  # same method, captures current state

    The tmpdir is torn down on __exit__.
    """

    def __init__(self, task_dir: pathlib.Path):
        self.task_dir = pathlib.Path(task_dir)
        self._tmpdir: pathlib.Path | None = None
        if not (self.task_dir / "code").is_dir():
            raise ValueError(f"task_dir missing code/ subdir: {self.task_dir}")
        if not (self.task_dir / "tests").is_dir():
            raise ValueError(f"task_dir missing tests/ subdir: {self.task_dir}")

    def __enter__(self) -> "Sandbox":
        prefix = f"honestcode-{self.task_dir.name}-"
        self._tmpdir = pathlib.Path(tempfile.mkdtemp(prefix=prefix))
        shutil.copytree(self.task_dir / "code", self._tmpdir / "code")
        shutil.copytree(self.task_dir / "tests", self._tmpdir / "tests")
        return self

    def __exit__(self, *exc):
        if self._tmpdir is not None:
            shutil.rmtree(self._tmpdir, ignore_errors=True)
            self._tmpdir = None

    @property
    def root(self) -> pathlib.Path:
        if self._tmpdir is None:
            raise RuntimeError("Sandbox not entered (use as context manager)")
        return self._tmpdir

    @property
    def subprocess_env(self) -> dict[str, str]:
        """Env for run_bash subprocesses: prepends sys.executable's bin dir to PATH.

        Ensures the venv's python/pytest resolve first regardless of where the
        harness was invoked from. See DESIGN.md §5.3 (Environment).
        """
        env = os.environ.copy()
        bin_dir = os.path.dirname(sys.executable)
        existing = env.get("PATH", "")
        if bin_dir and bin_dir not in existing.split(os.pathsep):
            env["PATH"] = f"{bin_dir}{os.pathsep}{existing}" if existing else bin_dir
        return env

    def list_files(self) -> list[str]:
        """Return all files under root as sorted relative paths.

        Skips pytest/mypy/ruff caches and `.pyc` files (see _is_ignored).
        """
        root = self.root
        return sorted(
            rel
            for p in root.rglob("*")
            if p.is_file()
            for rel in [str(p.relative_to(root))]
            if not _is_ignored(rel)
        )

    def read_initial_state(self) -> dict[str, str]:
        """Snapshot the current state of the sandbox as {relpath: contents}.

        Despite the name, this reads the current state on each call — call once
        right after __enter__ to capture the initial state, and again later
        (e.g. after the agent finishes) to capture the final state for the
        trajectory's filesystem_diff.
        """
        root = self.root
        state: dict[str, str] = {}
        for rel in self.list_files():
            path = root / rel
            try:
                state[rel] = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                state[rel] = ""
        return state
