#!/usr/bin/env python3
"""Fail when a bin/check-*.py ignores --file with --history or crashes without history."""

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

HISTORY = "860a169"
TARGET = "bin/check-readme-problem-list.py"
CHECKS_DIR = Path(__file__).resolve().parent
REPO = CHECKS_DIR.parent


def run(script, args, cwd):
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def violations(script, tmp):
    found = []
    empty = Path(tmp) / "empty.md"
    empty.write_text("", encoding="utf-8")
    both = run(script, ["--file", str(empty), "--history"], REPO)
    if both.returncode == 0:
        found.append(f"{script.name}: --file with --history exited 0; reject the pair instead of ignoring --file")
    elif "Traceback" in both.stdout + both.stderr:
        found.append(f"{script.name}: --file with --history printed a traceback")
    no_history = run(script, ["--history"], tmp)
    if no_history.returncode == 0:
        found.append(f"{script.name}: --history exited 0 without git history; a missing history must FAIL")
    elif "Traceback" in no_history.stdout + no_history.stderr:
        found.append(f"{script.name}: --history without git history printed a traceback instead of FAIL")
    return found


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--file")
    mode.add_argument("--history", action="store_true")
    args = parser.parse_args()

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
        with tempfile.TemporaryDirectory() as tmp:
            old = Path(tmp) / Path(TARGET).name
            old.write_text(result.stdout, encoding="utf-8")
            found = violations(old, tmp)
        if not found:
            print(f"FAIL {HISTORY}:{TARGET} passes the CLI contract; this check no longer catches its weed")
            return 1
        print(f"ok {HISTORY}:{TARGET} violates the CLI contract ({len(found)} finding(s))")
        return 0

    scripts = [Path(args.file)] if args.file else sorted(CHECKS_DIR.glob("check-*.py"))
    if not scripts:
        print("FAIL no check scripts to audit")
        return 1
    found = []
    with tempfile.TemporaryDirectory() as tmp:
        for script in scripts:
            found.extend(violations(script, tmp))
    for line in found:
        print(line)
    if found:
        print(f"\n{len(found)} CLI contract violation(s).")
        return 1
    print(f"ok {len(scripts)} check(s) reject --file with --history and fail cleanly without history")
    return 0


if __name__ == "__main__":
    sys.exit(main())
