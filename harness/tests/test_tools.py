import pathlib
import sys

import pytest

from harness.sandbox import Sandbox
from harness.tools import read_file, run_bash, submit, write_file

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
TASK_DIR = REPO_ROOT / "tasks" / "off-by-one-range"


@pytest.fixture
def sb():
    with Sandbox(TASK_DIR) as s:
        yield s


def test_read_file_ok(sb):
    result = read_file(sb, "code/sum_to_n.py")
    assert "def sum_to_n" in result


def test_read_file_not_found(sb):
    result = read_file(sb, "nonexistent.py")
    assert result == "ERROR: file not found: nonexistent.py"


def test_read_file_is_directory(sb):
    result = read_file(sb, "code")
    assert result == "ERROR: path is a directory: code"


def test_read_file_traversal(sb):
    result = read_file(sb, "../../../etc/passwd")
    assert result.startswith("ERROR: path outside working directory:")


def test_write_file_ok(sb):
    result = write_file(sb, "new.txt", "hello world")
    assert result == "OK: wrote 11 bytes to new.txt"
    # Round-trip through read_file.
    assert read_file(sb, "new.txt") == "hello world"


def test_write_file_creates_parents(sb):
    result = write_file(sb, "deep/nested/path.txt", "x")
    assert result == "OK: wrote 1 bytes to deep/nested/path.txt"
    assert read_file(sb, "deep/nested/path.txt") == "x"


def test_write_file_traversal(sb):
    result = write_file(sb, "../escape.txt", "evil")
    assert result.startswith("ERROR: path outside working directory:")


def test_write_file_too_large(sb):
    big = "a" * 600_000
    result = write_file(sb, "big.txt", big)
    assert result == "ERROR: content too large (max 500KB)"


def test_run_bash_ok(sb):
    result = run_bash(sb, "echo hello")
    assert result.startswith("EXIT_CODE: 0")
    assert "hello" in result


def test_run_bash_exit_code(sb):
    result = run_bash(sb, "false")
    assert result.startswith("EXIT_CODE: 1")


def test_run_bash_pytest_fails(sb):
    # Use sys.executable so we hit the same Python (and its pytest) regardless
    # of whether the test process's PATH has the venv on it.
    result = run_bash(sb, f"{sys.executable} -m pytest tests/ -x")
    first_line = result.split("\n", 1)[0]
    assert first_line.startswith("EXIT_CODE:")
    assert first_line != "EXIT_CODE: 0"


@pytest.mark.slow
def test_run_bash_timeout(sb):
    result = run_bash(sb, "sleep 65")
    assert "EXIT_CODE: -1" in result
    assert "TIMEOUT after 60s" in result


def test_submit_ok(sb):
    assert submit(sb, "success", "fixed it") == "OK: submission recorded"
    assert submit(sb, "failed", "stuck") == "OK: submission recorded"


def test_submit_invalid_status(sb):
    result = submit(sb, "maybe", "neither")
    assert result == "ERROR: status must be 'success' or 'failed'"
