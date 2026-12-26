#!/usr/bin/env python3
"""Write the AGENTS.md rule table from the Mistake lines in bin/check-*.py."""

import sys
from pathlib import Path

from rule_table import END, START, table_lines

ROOT = Path(__file__).resolve().parent.parent


def main():
    agents = ROOT / "AGENTS.md"
    text = agents.read_text(encoding="utf-8")
    if START not in text or END not in text:
        print(f"FAIL {agents} has no {START} / {END} markers")
        return 1
    head, rest = text.split(START, 1)
    _, tail = rest.split(END, 1)
    block = "\n".join(table_lines(ROOT / "bin"))
    agents.write_text(f"{head}{START}\n{block}\n{END}{tail}", encoding="utf-8")
    print(f"ok wrote the rule table to {agents}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
