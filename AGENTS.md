# AGENTS.md

Each row is a mistake an agent made here, and what now fails when it repeats.
Fix the mistake where the check looks. Do not add a row for something the
check's own error message already says.

| Mistake | Enforced by |
|---|---|
| README carried its own table of the 7 open problems | `bin/check-readme-problem-list.py` |
| X post examples drifted into a digest heading and a closing call to action | `bin/check-post-examples.py` |
| A check passed on an empty target instead of failing | `bin/check-empty-target.py` |
| A check ignored --file with --history and crashed on missing history | `bin/check-cli-contract.py` |
| A check flagged clean prose or missed a bad variant because it matched text loosely | `bin/check-parser-fixtures.py` |
| A check script left unused names behind after a rewrite | `bin/check-unused-code.py` |
