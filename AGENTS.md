# AGENTS.md

Each row is a mistake an agent made here, and what now fails when it repeats.
Fix the mistake where the check looks. Do not add a row for something the
check's own error message already says.

| Rule | Enforced by |
|---|---|
| List problems through the `label:problem` issue query, never by enumerating them in README | `bin/check-readme-problem-list.py` |
