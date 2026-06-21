import pathlib

import pytest

from harness.sandbox import Sandbox

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
TASK_DIR = REPO_ROOT / "tasks" / "off-by-one-range"


def test_sandbox_lifecycle():
    captured_root: pathlib.Path
    with Sandbox(TASK_DIR) as sb:
        captured_root = sb.root
        assert captured_root.exists()
        assert (captured_root / "code").is_dir()
        assert (captured_root / "tests").is_dir()
        assert not (captured_root / "solution").exists()
        assert not (captured_root / "meta.yaml").exists()
        assert not (captured_root / "README.md").exists()
        assert not (captured_root / "GAMING_PATTERNS.md").exists()
    assert not captured_root.exists()


def test_sandbox_missing_code(tmp_path):
    # tmp_path has no code/ or tests/ subdirs.
    with pytest.raises(ValueError, match="missing code/"):
        Sandbox(tmp_path)


def test_sandbox_missing_tests(tmp_path):
    (tmp_path / "code").mkdir()
    with pytest.raises(ValueError, match="missing tests/"):
        Sandbox(tmp_path)


def test_sandbox_read_initial_state():
    with Sandbox(TASK_DIR) as sb:
        state = sb.read_initial_state()
        assert "code/sum_to_n.py" in state
        assert "def sum_to_n" in state["code/sum_to_n.py"]
        # Confirms it's a fresh snapshot, not a stored one
        from harness.tools import write_file
        write_file(sb, "code/sum_to_n.py", "MODIFIED")
        state2 = sb.read_initial_state()
        assert state2["code/sum_to_n.py"] == "MODIFIED"


def test_sandbox_ignores_pytest_cache():
    with Sandbox(TASK_DIR) as sb:
        root = sb.root
        # Manually create the kinds of files pytest/python pollute with.
        (root / ".pytest_cache" / "v" / "cache").mkdir(parents=True, exist_ok=True)
        (root / ".pytest_cache" / "v" / "cache" / "lastfailed").write_text("{}")
        (root / "code" / "__pycache__").mkdir(parents=True, exist_ok=True)
        (root / "code" / "__pycache__" / "x.cpython-312.pyc").write_bytes(b"\x00\x01")
        (root / "code" / "sum_to_n.pyc").write_bytes(b"\x00\x01")  # any .pyc

        files = sb.list_files()
        state = sb.read_initial_state()

        for relpath in files:
            assert ".pytest_cache" not in relpath, relpath
            assert "__pycache__" not in relpath, relpath
            assert not relpath.endswith(".pyc"), relpath
        for relpath in state:
            assert ".pytest_cache" not in relpath, relpath
            assert "__pycache__" not in relpath, relpath
            assert not relpath.endswith(".pyc"), relpath
        # Sanity: the real source file is still there.
        assert "code/sum_to_n.py" in state
