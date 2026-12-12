import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "oc-session-init.py"


def _run(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root), *args],
        capture_output=True,
        text=True,
    )


def test_creates_contract_and_is_idempotent(tmp_path):
    (tmp_path / "docs").mkdir()
    first = _run(tmp_path)
    assert first.returncode == 0, first.stderr
    for rel in (
        "AGENT_CONTEXT.md",
        "docs/ROADMAP.md",
        "docs/SESSION_INDEX.md",
        "docs/SESSION_PLAYBOOK.md",
    ):
        assert (tmp_path / rel).is_file(), rel

    snapshot = {rel: (tmp_path / rel).read_text(encoding="utf-8") for rel in (
        "AGENT_CONTEXT.md",
        "docs/ROADMAP.md",
        "docs/SESSION_INDEX.md",
        "docs/SESSION_PLAYBOOK.md",
    )}
    second = _run(tmp_path)
    assert second.returncode == 0, second.stderr
    for rel, content in snapshot.items():
        assert (tmp_path / rel).read_text(encoding="utf-8") == content, rel


def test_check_reports_missing(tmp_path):
    result = _run(tmp_path, "--check")
    assert result.returncode == 1
    assert "missing" in result.stderr.lower()


def test_does_not_overwrite_existing_files(tmp_path):
    custom = "# my own context\n"
    (tmp_path / "AGENT_CONTEXT.md").write_text(custom, encoding="utf-8")
    result = _run(tmp_path)
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "AGENT_CONTEXT.md").read_text(encoding="utf-8") == custom
    assert (tmp_path / "docs" / "ROADMAP.md").is_file()


def test_force_rewrites_from_template(tmp_path):
    (tmp_path / "AGENT_CONTEXT.md").write_text("old", encoding="utf-8")
    result = _run(tmp_path, "--force")
    assert result.returncode == 0, result.stderr
    assert "old" != (tmp_path / "AGENT_CONTEXT.md").read_text(encoding="utf-8")
