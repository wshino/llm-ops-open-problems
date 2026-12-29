#!/usr/bin/env python3
"""Shared --file/--history CLI and git-history helpers for bin/check-*.py."""

import argparse
import ast
import subprocess


def parse_mode_args(parser=None):
    parser = parser or argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--file")
    mode.add_argument("--history", action="store_true")
    return parser.parse_args()


def read_history(revision, target):
    """Return revision:target text, or print FAIL and return None when it is unreadable."""
    result = subprocess.run(
        ["git", "show", f"{revision}:{target}"],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if result.returncode != 0:
        print(f"FAIL cannot read {revision}:{target}; shallow clone? git fetch --unshallow")
        return None
    return result.stdout


def history_refs(script):
    """Return the (revision, target) pairs a check declares in HISTORY or HISTORY_CASES."""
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
