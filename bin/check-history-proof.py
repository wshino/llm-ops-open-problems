#!/usr/bin/env python3
"""Fail when a check's declared history proof never names the file it replays.

Mistake: A check declared a history target it never read and replayed a commit without the weed
"""

import subprocess
import sys
import tempfile
from pathlib import Path

import check_support

HISTORY_CASES = [("d4aa475", "bin/check-rule-table.py")]
CHECKS_DIR = Path(__file__).resolve().parent
ROOT = CHECKS_DIR.parent


def violations(script):
    try:
        refs = check_support.history_refs(script)
    except (OSError, SyntaxError) as error:
        return [f"{script.name}: cannot read history declarations ({error})"]
    if not refs:
        return [f"{script.name}: declares no HISTORY or HISTORY_CASES revision"]
    found = []
    for revision, target in refs:
        exists = subprocess.run(
            ["git", "cat-file", "-e", f"{revision}:{target}"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        if exists.returncode != 0:
            found.append(f"{script.name}: history target {revision}:{target} does not exist")
            continue
        result = subprocess.run(
            [sys.executable, str(script), "--history"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        output = result.stdout + result.stderr
        if result.returncode != 0:
            found.append(f"{script.name}: --history exited {result.returncode} without proving {revision}:{target}")
        elif f"{revision}:{target}" not in output:
            found.append(f"{script.name}: --history output never names {revision}:{target}; it proves something else")
    return found


def main():
    args = check_support.parse_mode_args()

    if args.history:
        revision, target = HISTORY_CASES[0]
        text = check_support.read_history(revision, target)
        if text is None:
            return 1
        with tempfile.TemporaryDirectory() as tmp:
            bin_dir = Path(tmp) / "bin"
            bin_dir.mkdir()
            old = bin_dir / Path(target).name
            old.write_text(text, encoding="utf-8")
            for helper in ("check_support.py", "rule_table.py"):
                (bin_dir / helper).write_text((CHECKS_DIR / helper).read_text(encoding="utf-8"), encoding="utf-8")
            found = violations(old)
        if not found:
            print(f"FAIL {revision}:{target} passes the history proof check; this check no longer catches its weed")
            return 1
        print(f"ok {revision}:{target} violates the history proof contract ({len(found)} finding(s))")
        return 0

    scripts = [Path(args.file)] if args.file else sorted(CHECKS_DIR.glob("check-*.py"))
    if not scripts:
        print("FAIL no check scripts to audit")
        return 1
    found = []
    for script in scripts:
        found.extend(violations(script))
    for line in found:
        print(line)
    if found:
        print(f"\n{len(found)} history proof violation(s).")
        return 1
    print(f"ok {len(scripts)} check(s) name the file each history proof replays")
    return 0


if __name__ == "__main__":
    sys.exit(main())
