"""Tests for scripts/check_docs.py (T-13-07).

The checker is stdlib-only and runs as a subprocess: the contract under test is
its exit code and stderr, not internal function signatures. Each test builds a
minimal Markdown tree in tmp_path, so none of these tests depend on the
repository's current doc contents.
"""

import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "check_docs.py"
BASELINE = "439 passed, 0 skipped"


def write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def clean_root(tmp_path: Path) -> Path:
    write(tmp_path, "AGENTS.md", f"# Rules\n\nBaseline: **{BASELINE}**\n")
    write(tmp_path, "docs/README.md", "[Plan](plan.md#phase-13)\n")
    write(tmp_path, "docs/plan.md", "# Ledger\n")
    return tmp_path


def run_check(root: Path):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root)],
        capture_output=True,
        text=True,
    )


def test_clean_tree_passes(tmp_path):
    result = run_check(clean_root(tmp_path))
    assert result.returncode == 0, result.stderr
    assert "docs check OK" in result.stdout


def test_broken_relative_link_fails_and_names_target(tmp_path):
    root = clean_root(tmp_path)
    write(root, "docs/README.md", "[missing](missing.md)\n")
    result = run_check(root)
    assert result.returncode == 1
    assert "docs/README.md" in result.stderr
    assert "missing.md" in result.stderr


def test_stale_duplicate_count_fails_and_names_both_values(tmp_path):
    root = clean_root(tmp_path)
    write(root, "README.md", "Suite: 123 passed, 0 skipped\n")
    result = run_check(root)
    assert result.returncode == 1
    assert "123 passed" in result.stderr
    assert "439 passed" in result.stderr


def test_correct_duplicate_count_still_fails_single_source_rule(tmp_path):
    root = clean_root(tmp_path)
    write(root, "README.md", f"Suite: {BASELINE}\n")
    result = run_check(root)
    assert result.returncode == 1
    assert "duplicate current test count" in result.stderr
    assert "AGENTS.md" in result.stderr


def test_historical_docs_may_quote_old_counts(tmp_path):
    root = clean_root(tmp_path)
    write(root, "docs/plan.md", "Suite: 301 passed, 0 skipped\n")
    write(root, "docs/audit-old.md", "Suite: 398 passed, 0 skipped\n")
    write(root, "docs/progress/protocol_day01.md", "Suite: 256 passed, 2 skipped\n")
    write(root, "docs/superpowers/plans/old.md", "Suite: 237 passed, 2 skipped\n")
    write(root, "docs/issues/old.md", "Suite: 340 passed, 0 skipped\n")
    result = run_check(root)
    assert result.returncode == 0, result.stderr


def test_external_anchor_and_escaped_links(tmp_path):
    root = clean_root(tmp_path)
    write(root, "with space.md", "# Spaced\n")
    write(
        root,
        "docs/README.md",
        "[site](https://example.com/guide.md) [local](#phase) "
        "[spaced](..%2Fwith%20space.md)\n",
    )
    result = run_check(root)
    assert result.returncode == 0, result.stderr


def test_missing_canonical_baseline_fails(tmp_path):
    root = clean_root(tmp_path)
    (root / "AGENTS.md").unlink()
    result = run_check(root)
    assert result.returncode == 1
    assert "AGENTS.md missing" in result.stderr


def test_failing_run_is_not_a_current_count(tmp_path):
    root = clean_root(tmp_path)
    write(root, "README.md", "GPU evidence: 370 passed / 20 failed / 0 skipped\n")
    result = run_check(root)
    assert result.returncode == 0, result.stderr
