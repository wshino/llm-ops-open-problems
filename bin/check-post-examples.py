#!/usr/bin/env python3
"""Fail when the X post examples drift back to digest headings or a call to action."""

import argparse
import re
import subprocess
import sys
from pathlib import Path

TARGET = "docs/x-post-template.md"
HISTORY = "574c629"
DIGEST = {
    "今週の": "one post is one problem, not a weekly digest",
    "週次": "one post is one problem, not a weekly digest",
    "まとめ": "one post is one problem, not a weekly digest",
}
CALL_TO_ACTION = {
    "ぜひ": "no call to action; end on the issue URL",
    "お気軽に": "no call to action; end on the issue URL",
    "解けそうなものがあれば": "no call to action; end on the issue URL",
    "反応あれば": "no call to action; end on the issue URL",
}
HEADING = re.compile(r"^[^。、！？]{1,20}$")
FENCE = re.compile(r"^\s*(`{3,})")


def blocks(text):
    out, current, start, width = [], None, 0, 0
    for lineno, line in enumerate(text.splitlines(), 1):
        fence = FENCE.match(line)
        if fence:
            ticks = len(fence.group(1))
            if current is None:
                current, start, width = [], lineno, ticks
            elif ticks >= width and not line.strip()[ticks:].strip():
                out.append((start, current))
                current = None
            continue
        if current is not None:
            current.append((lineno, line))
    if current is not None:
        out.append((start, current))
    return out


def violations(text, label):
    found = []
    for _, block in blocks(text):
        for lineno, line in block:
            line = line.strip()
            phrases = dict(CALL_TO_ACTION)
            if HEADING.match(line):
                phrases.update(DIGEST)
            seen = set()
            for phrase, why in phrases.items():
                if phrase in line and why not in seen:
                    seen.add(why)
                    found.append(f"{label}:{lineno}: {phrase}: {why} -> {line}")
    return found


def history_text():
    try:
        return subprocess.run(
            ["git", "show", f"{HISTORY}:{TARGET}"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
    except subprocess.CalledProcessError:
        return None


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--file")
    mode.add_argument("--history", action="store_true")
    args = parser.parse_args()

    label = f"{HISTORY}:{TARGET}" if args.history else (args.file or TARGET)
    if args.history:
        text = history_text()
        if text is None:
            print(f"FAIL cannot read {label}; this check needs the full history (git fetch --unshallow)")
            return 1
    else:
        text = Path(label).read_text(encoding="utf-8")

    if not blocks(text):
        print(f"FAIL {label}: no fenced example block; nothing to check")
        return 1

    found = violations(text, label)
    if args.history:
        if not found:
            print(f"FAIL {label} passes; this check no longer catches its weed")
            return 1
        print(f"ok {label} is caught ({len(found)} violations)")
        return 0

    for line in found:
        print(line)
    if found:
        print(f"\n{len(found)} promo-voice line(s) in an example post.")
        return 1
    print(f"ok {label} examples stay in personal voice")
    return 0


if __name__ == "__main__":
    sys.exit(main())
