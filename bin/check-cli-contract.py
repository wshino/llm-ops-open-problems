#!/usr/bin/env python3
"""Fail when a bin/check-*.py ignores --file with --history or crashes without history.

Mistake: A check ignored --file with --history and crashed on missing history
"""

import ast
import subprocess
import sys
import tempfile
from pathlib import Path

import check_support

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


def uses_support(script):
    try:
        tree = ast.parse(script.read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        return False
    for node in ast.walk(tree):
        if isinstance(node, ast.Import) and any(alias.name == "check_support" for alias in node.names):
            return True
        if isinstance(node, ast.ImportFrom) and node.module == "check_support":
            return True
    return False


def violations(script, tmp):
    found = []
    if not uses_support(script):
        found.append(f"{script.name}: copies its own CLI/history code; import bin/check_support.py instead")
    empty = Path(tmp) / "empty.md"
    empty.write_text("", encoding="utf-8")
    both = run(script, ["--file", str(empty), "--history"], REPO)
    both_output = both.stdout + both.stderr
    if both.returncode == 0:
        found.append(f"{script.name}: --file with --history exited 0; reject the pair instead of ignoring --file")
    elif both.returncode != 2 or "Traceback" in both_output:
        found.append(
            f"{script.name}: --file with --history exited {both.returncode}; argparse must reject the pair with exit 2"
        )
    no_history = run(script, ["--history"], tmp)
    no_history_output = no_history.stdout + no_history.stderr
    if no_history.returncode == 0:
        found.append(f"{script.name}: --history exited 0 without git history; a missing history must FAIL")
    elif "Traceback" in no_history_output:
        found.append(f"{script.name}: --history without git history printed a traceback instead of FAIL")
    elif no_history.returncode != 1 or "FAIL" not in no_history_output:
        found.append(
            f"{script.name}: --history without git history exited {no_history.returncode} without FAIL; a missing history must FAIL with exit 1"
        )
    return found


def main():
    args = check_support.parse_mode_args()

    if args.history:
        text = check_support.read_history(HISTORY, TARGET)
        if text is None:
            return 1
        with tempfile.TemporaryDirectory() as tmp:
            old = Path(tmp) / Path(TARGET).name
            old.write_text(text, encoding="utf-8")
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
