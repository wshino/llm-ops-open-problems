# AGENTS.md

Each row is a mistake an agent made here, and what now fails when it repeats.
Fix the mistake where the check looks. The table is generated from each
check's docstring `Mistake:` line; edit the check and run `bin/render-rule-table.py`.

<!-- rule-table:start -->
| Mistake | Enforced by |
|---|---|
| A check ignored --file with --history and crashed on missing history | `bin/check-cli-contract.py` |
| A check passed on an empty target instead of failing | `bin/check-empty-target.py` |
| A check script committed bin/__pycache__/*.pyc | `bin/check-generated-files.py` |
| A check declared a history target it never read and replayed a commit without the weed | `bin/check-history-proof.py` |
| A check flagged clean prose or missed a bad variant because it matched text loosely | `bin/check-parser-fixtures.py` |
| X post examples drifted into a digest heading and a closing call to action | `bin/check-post-examples.py` |
| README carried its own table of the 7 open problems | `bin/check-readme-problem-list.py` |
| The rule table and Doctor path drifted from the checks, and every garden PR conflicted on AGENTS.md. | `bin/check-rule-table.py` |
| A check script left unused names behind after a rewrite. | `bin/check-unused-code.py` |
<!-- rule-table:end -->
