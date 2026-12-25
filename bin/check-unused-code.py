#!/usr/bin/env python3
"""Fail when a bin/check-*.py leaves an unused import, constant, or local variable behind.

Mistake: A check script left unused names behind after a rewrite.
"""

import argparse
import ast
import subprocess
import sys
from pathlib import Path

HISTORY = "49e099a"
TARGET = "bin/check-parser-fixtures.py"
CHECKS_DIR = Path(__file__).resolve().parent


def bound_names(node):
    if isinstance(node, ast.Name):
        return [node]
    if isinstance(node, (ast.Tuple, ast.List)):
        out = []
        for elt in node.elts:
            out.extend(bound_names(elt))
        return out
    if isinstance(node, ast.Starred):
        return bound_names(node.value)
    return []


def import_names(node):
    names = []
    if isinstance(node, ast.Import):
        for alias in node.names:
            names.append((alias.asname or alias.name.split(".")[0], node.lineno))
    elif isinstance(node, ast.ImportFrom):
        for alias in node.names:
            if alias.name == "*":
                continue
            names.append((alias.asname or alias.name, node.lineno))
    return names


def collect_loads(tree):
    return {node.id for node in ast.walk(tree) if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)}


def walk_scope(nodes):
    for node in nodes:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        yield node
        yield from walk_scope(ast.iter_child_nodes(node))


def analyze_scope(body_nodes, all_loads, label, findings):
    assigned = {}
    for node in body_nodes:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                for name in bound_names(target):
                    assigned.setdefault(name.id, node.lineno)
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            for name in bound_names(node.target):
                assigned.setdefault(name.id, node.lineno)
        elif isinstance(node, ast.AugAssign):
            for name in bound_names(node.target):
                assigned.setdefault(name.id, node.lineno)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for name, lineno in import_names(node):
                assigned.setdefault(name, lineno)
        elif isinstance(node, (ast.For, ast.AsyncFor)):
            for name in bound_names(node.target):
                assigned.setdefault(name.id, node.lineno)
        elif isinstance(node, (ast.With, ast.AsyncWith)):
            for item in node.items:
                if item.optional_vars is not None:
                    for name in bound_names(item.optional_vars):
                        assigned.setdefault(name.id, node.lineno)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            assigned.setdefault(node.name, node.lineno)
        elif isinstance(node, ast.NamedExpr):
            for name in bound_names(node.target):
                assigned.setdefault(name.id, node.lineno)
    for name, lineno in sorted(assigned.items(), key=lambda item: (item[1], item[0])):
        if name.startswith("_"):
            continue
        if name not in all_loads:
            findings.append(f"{label}:{lineno}: unused name '{name}'")


def analyze_source(source, label):
    if not source.strip():
        return [f"{label}: empty file; nothing to inspect"]
    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        return [f"{label}: not valid Python ({error.msg})"]
    if not tree.body:
        return [f"{label}: no statements; nothing to inspect"]
    findings = []
    module_loads = collect_loads(tree)
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fn_loads = collect_loads(node)
            local_nodes = [
                child
                for stmt in node.body
                for child in ast.walk(stmt)
                if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            ]
            analyze_scope(local_nodes, fn_loads, f"{label}:{node.name}", findings)
    analyze_scope(list(walk_scope(tree.body)), module_loads, label, findings)
    return findings


def run_file(path):
    return analyze_source(Path(path).read_text(encoding="utf-8"), str(path))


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
        findings = analyze_source(result.stdout, f"{HISTORY}:{TARGET}")
        if not findings:
            print(f"FAIL {HISTORY}:{TARGET} has no unused names; this check no longer catches its weed")
            return 1
        print(f"ok {HISTORY}:{TARGET} leaves {len(findings)} unused name(s)")
        return 0

    targets = [Path(args.file)] if args.file else sorted(CHECKS_DIR.glob("check-*.py"))
    if not targets:
        print("FAIL no check scripts to audit")
        return 1
    findings = []
    for target in targets:
        findings.extend(run_file(target))
    for line in findings:
        print(line)
    if findings:
        print(f"\n{len(findings)} unused name(s) in check scripts.")
        return 1
    print(f"ok {len(targets)} check(s) leave no unused names")
    return 0


if __name__ == "__main__":
    sys.exit(main())
