"""Render the AGENTS.md rule table from each check script's docstring."""

import ast
from pathlib import Path

START = "<!-- rule-table:start -->"
END = "<!-- rule-table:end -->"


def mistake(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docstring = ast.get_docstring(tree) or ""
    for line in docstring.splitlines():
        if line.startswith("Mistake: "):
            return line[len("Mistake: "):].strip()
    return None


def table_lines(checks_dir):
    lines = ["| Mistake | Enforced by |", "|---|---|"]
    for path in sorted(checks_dir.glob("check-*.py")):
        text = mistake(path)
        if text is None:
            lines.append(f"| MISSING Mistake line in {path.name} | `bin/{path.name}` |")
        else:
            lines.append(f"| {text} | `bin/{path.name}` |")
    return lines
