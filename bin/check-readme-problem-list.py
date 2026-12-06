#!/usr/bin/env python3
"""Fail when README enumerates problems instead of pointing at the issue query."""

import argparse
import re
import subprocess
import sys
from pathlib import Path

TARGET = "README.md"
HISTORY = "574c629"
LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+\.|\|)")
PROBLEM_LINK = re.compile(
    r"\]\((?:(?:\./)?seeds/|(?:https://github\.com/wshino/llm-ops-open-problems)?/issues/\d+)"
)
FIX = (
    "list problems with the label:problem issue query in README "
    "'## いま挙がっている問題', not by enumerating them"
)


def violations(text, label):
    found = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if LIST_ITEM.match(line) and PROBLEM_LINK.search(line):
            found.append(f"{label}:{lineno}: {line.strip()}")
    return found


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", default=TARGET)
    parser.add_argument("--history", action="store_true")
    args = parser.parse_args()

    if args.history:
        old = subprocess.run(
            ["git", "show", f"{HISTORY}:{TARGET}"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        found = violations(old, f"{HISTORY}:{TARGET}")
        if not found:
            print(f"FAIL {HISTORY}:{TARGET} passes; this check no longer catches its weed")
            return 1
        print(f"ok {HISTORY}:{TARGET} is caught ({len(found)} violations)")
        return 0

    found = violations(Path(args.file).read_text(), args.file)
    for line in found:
        print(line)
    if found:
        print(f"\n{len(found)} enumerated problem link(s). {FIX}")
        return 1
    print(f"ok {args.file} lists problems through the issue query")
    return 0


if __name__ == "__main__":
    sys.exit(main())
