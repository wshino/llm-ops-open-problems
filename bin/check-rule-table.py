#!/usr/bin/env python3
"""Fail when the AGENTS.md rule table or the skill's Doctor refs drift from bin/check-*.py.

Mistake: The rule table and Doctor path drifted from the checks, and every garden PR conflicted on AGENTS.md.
"""

import argparse
import ast
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from rule_table import END, START, table_lines

HISTORY_CASES = [("5a29a9e", "bin/check-post-examples.py")]
CHECKS_DIR = Path(__file__).resolve().parent
ROOT = CHECKS_DIR.parent
SKILL = Path(".cursor/skills/verify-docs-checks/SKILL.md")
DOCTOR_REF = re.compile(r"git cat-file -e ([0-9a-f]{7,}:[^\s&]+)")


def history_refs(script):
    tree = ast.parse(script.read_text(encoding="utf-8"))
    values = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                values[node.targets[0].id] = ast.literal_eval(node.value)
            except (ValueError, SyntaxError):
                continue
    refs = []
    if isinstance(values.get("HISTORY"), str) and isinstance(values.get("TARGET"), str):
        refs.append((values["HISTORY"], values["TARGET"]))
    cases = values.get("HISTORY_CASES")
    if isinstance(cases, (list, tuple)):
        for item in cases:
            if isinstance(item, (list, tuple)) and len(item) == 2 and all(isinstance(part, str) for part in item):
                refs.append((item[0], item[1]))
    return refs


def validate(root, git_root):
    findings = []
    checks_dir = root / "bin"
    scripts = sorted(checks_dir.glob("check-*.py"))
    if not scripts:
        findings.append("bin/ has no check-*.py; nothing enforces the rule table")
        return findings

    agents = root / "AGENTS.md"
    expected = table_lines(checks_dir)
    if not agents.exists():
        findings.append(f"{agents} is missing; record each check's mistake with bin/render-rule-table.py")
    else:
        text = agents.read_text(encoding="utf-8")
        if START not in text or END not in text:
            findings.append(f"AGENTS.md has no {START} / {END} markers; run bin/render-rule-table.py")
        else:
            actual = text.split(START, 1)[1].split(END, 1)[0].strip("\n").splitlines()
            if actual != expected:
                findings.append("AGENTS.md rule table is out of sync with bin/check-*.py; run bin/render-rule-table.py")

    declared = set()
    for script in scripts:
        tree = ast.parse(script.read_text(encoding="utf-8"))
        docstring = ast.get_docstring(tree) or ""
        if not any(line.startswith("Mistake: ") for line in docstring.splitlines()):
            findings.append(f"{script.name}: docstring has no 'Mistake:' line; add one for bin/render-rule-table.py")
        refs = history_refs(script)
        if not refs:
            findings.append(f"{script.name}: declares no HISTORY or HISTORY_CASES revision")
        for revision, target in refs:
            declared.add(f"{revision}:{target}")
            result = subprocess.run(
                ["git", "cat-file", "-e", f"{revision}:{target}"],
                cwd=git_root,
                capture_output=True,
                text=True,
            )
            if result.returncode != 0:
                findings.append(f"{script.name}: history ref {revision}:{target} does not exist")

    skill = root / SKILL
    if skill.exists():
        for ref in DOCTOR_REF.findall(skill.read_text(encoding="utf-8")):
            if ref not in declared:
                findings.append(f"SKILL.md Doctor asserts {ref}, but no bin/check-*.py reads it")
    return findings


def materialize(revision, tmp):
    listing = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", revision],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if listing.returncode != 0:
        return False
    for path in listing.stdout.splitlines():
        if not (path == "AGENTS.md" or path == str(SKILL) or re.match(r"^bin/check-.*\.py$", path)):
            continue
        shown = subprocess.run(
            ["git", "show", f"{revision}:{path}"],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        if shown.returncode != 0:
            return False
        dest = Path(tmp) / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(shown.stdout, encoding="utf-8")
    return True


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--file")
    mode.add_argument("--history", action="store_true")
    parser.add_argument("--root")
    args = parser.parse_args()

    if args.history:
        revision = HISTORY_CASES[0][0]
        with tempfile.TemporaryDirectory() as tmp:
            if not materialize(revision, tmp):
                print(f"FAIL cannot read {revision}; shallow clone? git fetch --unshallow")
                return 1
            findings = validate(Path(tmp), ROOT)
        if not findings:
            print(f"FAIL {revision} passes the rule-table check; this check no longer catches its weed")
            return 1
        print(f"ok {revision} drifts from the checks ({len(findings)} finding(s))")
        return 0

    if args.root:
        findings = validate(Path(args.root), ROOT)
    elif args.file:
        path = Path(args.file)
        if not path.exists():
            print(f"FAIL {path} does not exist")
            return 1
        text = path.read_text(encoding="utf-8")
        findings = []
        if START not in text or END not in text:
            findings.append(f"{path} has no {START} / {END} markers; run bin/render-rule-table.py")
        else:
            actual = text.split(START, 1)[1].split(END, 1)[0].strip("\n").splitlines()
            if actual != table_lines(CHECKS_DIR):
                findings.append(f"{path} rule table is out of sync with bin/check-*.py; run bin/render-rule-table.py")
    else:
        findings = validate(ROOT, ROOT)

    for line in findings:
        print(line)
    if findings:
        print(f"\n{len(findings)} rule-table finding(s).")
        return 1
    print("ok the rule table and Doctor refs match bin/check-*.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
