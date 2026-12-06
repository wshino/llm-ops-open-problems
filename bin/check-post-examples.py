#!/usr/bin/env python3
"""Fail when the X post examples drift back to digest headings or a call to action."""

import argparse
import re
import subprocess
import sys
from pathlib import Path

TARGET = "docs/x-post-template.md"
HISTORY = "574c629"
BANNED = {
    "今週の": "one post is one problem, not a weekly digest",
    "週次の未解決問題": "one post is one problem, not a weekly digest",
    "ぜひ": "no call to action; end on the issue URL",
    "お気軽に": "no call to action; end on the issue URL",
    "解けそうなものがあれば": "no call to action; end on the issue URL",
}
FENCE = re.compile(r"^\s*```")


def violations(text, label):
    found = []
    inside = False
    for lineno, line in enumerate(text.splitlines(), 1):
        if FENCE.match(line):
            inside = not inside
            continue
        if not inside:
            continue
        for phrase, why in BANNED.items():
            if phrase in line:
                found.append(f"{label}:{lineno}: {phrase}: {why} -> {line.strip()}")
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
        print(f"\n{len(found)} promo-voice line(s) in an example post.")
        return 1
    print(f"ok {args.file} examples stay in personal voice")
    return 0


if __name__ == "__main__":
    sys.exit(main())
