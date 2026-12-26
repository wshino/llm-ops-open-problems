#!/usr/bin/env python3
"""Fail when the X post examples drift back to digest headings or a call to action.

Mistake: X post examples drifted into a digest heading and a closing call to action
"""

import re
import sys
from pathlib import Path

import check_support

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


def example_lines(text):
    out, inside, width = [], False, 0
    for lineno, line in enumerate(text.splitlines(), 1):
        fence = FENCE.match(line)
        if fence:
            ticks = len(fence.group(1))
            if not inside:
                inside, width = True, ticks
            elif ticks >= width and not line.strip()[ticks:].strip():
                inside = False
            continue
        if inside:
            out.append((lineno, line))
    return out


def violations(lines, label):
    found = []
    for lineno, line in lines:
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


def main():
    args = check_support.parse_mode_args()

    label = f"{HISTORY}:{TARGET}" if args.history else (args.file or TARGET)
    if args.history:
        text = check_support.read_history(HISTORY, TARGET)
        if text is None:
            return 1
    else:
        text = Path(label).read_text(encoding="utf-8")

    lines = example_lines(text)
    if not any(line.strip() for _, line in lines):
        print(f"FAIL {label}: no fenced example block with content; nothing to check")
        return 1

    found = violations(lines, label)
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
