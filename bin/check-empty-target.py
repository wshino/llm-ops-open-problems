#!/usr/bin/env python3
"""Fail when a bin/check-*.py passes on an empty file instead of failing.

Mistake: A check passed on an empty target instead of failing
"""

import subprocess
import sys
import tempfile
from pathlib import Path

import check_support

HISTORY = "5a29a9e"
TARGET = "bin/check-post-examples.py"
CHECKS_DIR = Path(__file__).resolve().parent


def run_check(script, target):
    return subprocess.run(
        [sys.executable, str(script), "--file", str(target)],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def audit(scripts, empty):
    findings = []
    for script in scripts:
        result = run_check(script, empty)
        if result.returncode == 0:
            findings.append(f"{script.name}: passed on an empty file; a check with nothing to inspect must FAIL")
        elif result.returncode != 1:
            findings.append(
                f"{script.name}: exited {result.returncode} on an empty file; expected exit 1 from a failing check"
            )
    return findings


def main():
    args = check_support.parse_mode_args()

    if args.history:
        text = check_support.read_history(HISTORY, TARGET)
        if text is None:
            return 1
        with tempfile.TemporaryDirectory() as tmp:
            old = Path(tmp) / Path(TARGET).name
            old.write_text(text, encoding="utf-8")
            empty = Path(tmp) / "empty.md"
            empty.write_text("", encoding="utf-8")
            old_result = run_check(old, empty)
        if old_result.returncode != 0:
            print(
                f"FAIL {HISTORY}:{TARGET} exited {old_result.returncode} on an empty file; "
                "this check no longer passes on an empty file"
            )
            return 1
        print(f"ok {HISTORY}:{TARGET} passes on an empty file")
        return 0

    scripts = [Path(args.file)] if args.file else sorted(CHECKS_DIR.glob("check-*.py"))
    if not scripts:
        print("FAIL no check scripts to audit")
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        empty = Path(tmp) / "empty.md"
        empty.write_text("", encoding="utf-8")
        findings = audit(scripts, empty)
    for line in findings:
        print(line)
    if findings:
        print(f"\n{len(findings)} check(s) pass or fail unclearly on an empty file.")
        return 1
    print(f"ok {len(scripts)} check(s) fail with exit 1 on an empty file")
    return 0


if __name__ == "__main__":
    sys.exit(main())
