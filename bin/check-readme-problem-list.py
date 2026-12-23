#!/usr/bin/env python3
"""Fail when README enumerates problems instead of pointing at the issue query.

Mistake: README carried its own table of the 7 open problems
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

TARGET = "README.md"
HISTORY = "574c629"
SECTION = "いま挙がっている問題"
HEADING = re.compile(r"^#{1,6}\s")
SECTION_HEADING = re.compile(rf"^#{{1,6}}\s*{SECTION}\s*$")
LIST_ROW = re.compile(r"^\s*(?:[-*+]\s|\d+\.\s|\|)")
THEMATIC_BREAK = re.compile(r"^\s*([-*_])(?:\s*\1){2,}\s*$")
FIX = (
    "list problems with the label:problem issue query in README "
    f"'## {SECTION}', not by listing them in that section"
)


def rows_in_section(lines):
    """Return the (lineno, line) pairs under the problems heading, or None when it is absent."""
    start = next((i for i, line in enumerate(lines) if SECTION_HEADING.match(line)), None)
    if start is None:
        return None
    end = next(
        (i for i in range(start + 1, len(lines)) if HEADING.match(lines[i])),
        len(lines),
    )
    return [(i + 1, lines[i]) for i in range(start + 1, end)]


def violations(rows, label):
    return [
        f"{label}:{lineno}: {line.strip()}"
        for lineno, line in rows
        if LIST_ROW.match(line) and not THEMATIC_BREAK.match(line)
    ]


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--file")
    mode.add_argument("--history", action="store_true")
    args = parser.parse_args()
    path = args.file or TARGET

    if args.history:
        result = subprocess.run(
            ["git", "show", f"{HISTORY}:{TARGET}"],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        if result.returncode != 0:
            print(f"FAIL cannot read {HISTORY}:{TARGET}; shallow clone? git fetch --unshallow")
            return 1
        rows = rows_in_section(result.stdout.splitlines()) or []
        found = violations(rows, f"{HISTORY}:{TARGET}")
        if not found:
            print(f"FAIL {HISTORY}:{TARGET} passes; this check no longer catches its weed")
            return 1
        print(f"ok {HISTORY}:{TARGET} is caught ({len(found)} violations)")
        return 0

    rows = rows_in_section(Path(path).read_text(encoding="utf-8").splitlines())
    if rows is None:
        print(f"{path} has no '## {SECTION}' section, so nothing is checked. {FIX}")
        return 1

    found = violations(rows, path)
    for line in found:
        print(line)
    if found:
        print(f"\n{len(found)} enumerated problem row(s). {FIX}")
        return 1
    print(f"ok {path} lists problems through the issue query")
    return 0


if __name__ == "__main__":
    sys.exit(main())
