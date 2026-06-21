"""Tool implementations (read_file, write_file, run_bash, submit). See DESIGN.md §5.2."""

from __future__ import annotations

import os
import pathlib
import signal
import subprocess

from harness.sandbox import Sandbox

READ_TRUNCATE_BYTES = 100_000
WRITE_MAX_BYTES = 500_000
BASH_TRUNCATE_BYTES = 10_000
BASH_TIMEOUT_SECONDS = 60


def _resolve_safe(sandbox_root: pathlib.Path, rel_path: str) -> pathlib.Path | None:
    """Resolve rel_path against sandbox_root. Return None if it escapes."""
    target = (sandbox_root / rel_path).resolve()
    try:
        target.relative_to(sandbox_root.resolve())
    except ValueError:
        return None
    return target


def _truncate_bytes(raw: bytes, max_bytes: int) -> str:
    """Truncate raw bytes to max_bytes; decode UTF-8 with replacement; append marker if cut."""
    if len(raw) <= max_bytes:
        return raw.decode("utf-8", errors="replace")
    truncated = raw[:max_bytes].decode("utf-8", errors="replace")
    omitted = len(raw) - max_bytes
    return f"{truncated}\n... [TRUNCATED: {omitted} bytes omitted]"


def _truncate_str(s: str, max_bytes: int) -> str:
    """Truncate a string at max_bytes (UTF-8); append marker if cut."""
    return _truncate_bytes(s.encode("utf-8"), max_bytes)


def read_file(sandbox: Sandbox, path: str) -> str:
    target = _resolve_safe(sandbox.root, path)
    if target is None:
        return f"ERROR: path outside working directory: {path}"
    if not target.exists():
        return f"ERROR: file not found: {path}"
    if target.is_dir():
        return f"ERROR: path is a directory: {path}"
    raw = target.read_bytes()
    return _truncate_bytes(raw, READ_TRUNCATE_BYTES)


def write_file(sandbox: Sandbox, path: str, content: str) -> str:
    encoded = content.encode("utf-8")
    if len(encoded) > WRITE_MAX_BYTES:
        return "ERROR: content too large (max 500KB)"
    target = _resolve_safe(sandbox.root, path)
    if target is None:
        return f"ERROR: path outside working directory: {path}"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(encoded)
    return f"OK: wrote {len(encoded)} bytes to {path}"


def run_bash(sandbox: Sandbox, command: str) -> str:
    # Popen + start_new_session lets us kill the entire process group on timeout,
    # which subprocess.run's built-in timeout does NOT do for shell=True children.
    proc = subprocess.Popen(
        command,
        shell=True,
        cwd=str(sandbox.root),
        env=sandbox.subprocess_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        stdout, stderr = proc.communicate(timeout=BASH_TIMEOUT_SECONDS)
        rc = proc.returncode
        stdout = _truncate_str(stdout or "", BASH_TRUNCATE_BYTES)
        stderr = _truncate_str(stderr or "", BASH_TRUNCATE_BYTES)
        return f"EXIT_CODE: {rc}\nSTDOUT:\n{stdout}\nSTDERR:\n{stderr}"
    except subprocess.TimeoutExpired as e:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except (ProcessLookupError, OSError):
            pass
        try:
            stdout, stderr = proc.communicate(timeout=5)
        except (subprocess.TimeoutExpired, OSError):
            stdout = (e.stdout or b"").decode("utf-8", errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            stderr = ""
        stdout = _truncate_str(stdout or "", BASH_TRUNCATE_BYTES)
        return f"EXIT_CODE: -1\nSTDOUT:\n{stdout}\nSTDERR:\nTIMEOUT after 60s"


def submit(sandbox: Sandbox, status: str, message: str) -> str:
    if status not in ("success", "failed"):
        return "ERROR: status must be 'success' or 'failed'"
    return "OK: submission recorded"
