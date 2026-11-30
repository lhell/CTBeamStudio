#!/usr/bin/env python
"""Check docs consistency: relative links and the single-source test count (T-13-07).

    python scripts/check_docs.py [--root PATH]

Two rules, both enforced on every Markdown file in the tree:

1. Every relative link target must exist. External URLs, mailto links and
   same-page anchors are ignored; URL-escaped targets are unescaped first.
2. The current test count lives only in ``AGENTS.md`` (test bar). Other
   current-facing docs must not quote a suite count at all — they point to
   ``AGENTS.md``. Dated records (``docs/plan.md``, audits, protocols,
   superpowers docs, issue notes) may quote historical counts; so may a
   failing run such as ``370 passed / 20 failed``, which the pattern below
   deliberately does not match.

Exit codes: 0 = consistent, 1 = at least one problem (details on stderr).
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote

LINK_RE = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
COUNT_RE = re.compile(
    r"(?<![\d.])(\d+)\s+passed\s*(?:,|/)\s*(\d+)\s+skipped", re.IGNORECASE
)
SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")

CANONICAL = "AGENTS.md"
# Historical / non-current docs: their counts are evidence of a past baseline.
EXEMPT_FILES = {
    "docs/plan.md",
    "docs/public-release-cleanup.md",
    "docs/testing-setup-hint.md",
}
EXEMPT_DIRS = ("docs/audit-", "docs/progress/", "docs/superpowers/", "docs/issues/")
SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", "node_modules"}


def markdown_files(root: Path) -> list[Path]:
    """Return all Markdown files in the tree, sorted for stable output."""
    return sorted(p for p in root.rglob("*.md") if not SKIP_DIRS.intersection(p.parts))


def line_of(text: str, position: int) -> int:
    return text.count("\n", 0, position) + 1


def check_links(root: Path, files: list[Path], errors: list[str]) -> int:
    checked = 0
    for path in files:
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        for match in LINK_RE.finditer(text):
            target = match.group(1)
            if (
                target.startswith("#")
                or target.startswith("//")
                or SCHEME_RE.match(target)
            ):
                continue
            target = unquote(target.strip("<>"))
            anchor, _, _ = target.partition("#")
            if not anchor:
                continue
            resolved = (path.parent / anchor).resolve()
            checked += 1
            if not resolved.exists():
                errors.append(
                    f"{rel}:{line_of(text, match.start())}: broken link '{target}'"
                )
    return checked


def is_current_doc(rel: str) -> bool:
    return (
        rel != CANONICAL and rel not in EXEMPT_FILES and not rel.startswith(EXEMPT_DIRS)
    )


def canonical_count(root: Path, errors: list[str]) -> tuple[int, int] | None:
    path = root / CANONICAL
    if not path.is_file():
        errors.append(f"{CANONICAL} missing: the test-count baseline must live there")
        return None
    text = path.read_text(encoding="utf-8", errors="replace")
    found = {(int(m.group(1)), int(m.group(2))) for m in COUNT_RE.finditer(text)}
    if len(found) != 1:
        errors.append(
            f"{CANONICAL}: expected exactly one current test count "
            f"(N passed, M skipped), found {len(found)}"
        )
        return None
    return found.pop()


def check_counts(
    root: Path, files: list[Path], baseline: tuple[int, int] | None, errors: list[str]
) -> None:
    if baseline is None:
        return
    for path in files:
        rel = path.relative_to(root).as_posix()
        if not is_current_doc(rel):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for match in COUNT_RE.finditer(text):
            value = (int(match.group(1)), int(match.group(2)))
            where = f"{rel}:{line_of(text, match.start())}"
            if value != baseline:
                errors.append(
                    f"{where}: stale test count {value[0]} passed, {value[1]} skipped; "
                    f"{CANONICAL} says {baseline[0]} passed, {baseline[1]} skipped"
                )
            else:
                errors.append(
                    f"{where}: duplicate current test count; "
                    f"say 'current count in {CANONICAL}' instead"
                )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."), help="repo root")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    files = markdown_files(root)
    errors: list[str] = []
    links = check_links(root, files, errors)
    check_counts(root, files, canonical_count(root, errors), errors)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        print(f"docs check failed: {len(errors)} problem(s)", file=sys.stderr)
        return 1
    print(f"docs check OK: {len(files)} markdown files, {links} relative links")
    return 0


if __name__ == "__main__":
    sys.exit(main())
