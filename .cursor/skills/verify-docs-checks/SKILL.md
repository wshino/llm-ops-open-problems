---
name: verify-docs-checks
description: Prove that bin/check-*.py still fails on the commit that carried its weed and still passes on the current docs. Use after editing a check, its target doc, or before claiming the docs checks work.
---

# Verify docs checks

There is no app to launch. The real artifact is the check script plus the commit
that carried the mistake it prevents. Every check in `bin/check-*.py` declares
the history it replays in `HISTORY` or `HISTORY_CASES`, and
`bin/check-rule-table.py` keeps the AGENTS.md rule table and the Doctor ref
below in sync with the checks.

## Launch

Nothing to start. One read-only run of the whole suite:

```bash
bin/verify-checks.sh
```

## Doctor

Full history is required, because each check replays an old commit.

```bash
git cat-file -e 574c629:README.md && echo history-ok
```

`bin/check-rule-table.py` asserts every declared `HISTORY` / `HISTORY_CASES`
ref exists and every `git cat-file -e` ref in this file is read by a check.
`shallow` or partial clones fail this. Fix with `git fetch --unshallow`.

## Drive

```bash
python3 bin/check-readme-problem-list.py            # working tree, expects exit 0
python3 bin/check-readme-problem-list.py --history  # old commit, expects exit 0 = caught
```

`--history` inverts the meaning of success on purpose. It exits 0 only when the
historical file still violates the rule, and exits 1 with `this check no longer
catches its weed` when the rule stopped catching it. Read the word, not the exit
code alone.

## Evidence

Paste the full `bin/verify-checks.sh` output. It must end in `PASS`, with one
`ok ...` line per check for both the working tree and `--history`. A run whose
only evidence is the working-tree pass proves nothing about the weed.

To see a check go red on purpose, point it at a copy of the bad version:

```bash
git show 574c629:README.md > /tmp/old-README.md
python3 bin/check-readme-problem-list.py --file /tmp/old-README.md   # expects exit 1
```

## Cleanup

The suite writes nothing. Remove `/tmp/old-*.md` copies if you made them. Never
delete the pasted output; it is the proof.

## Helpers

`bin/verify-checks.sh` loops every `bin/check-*.py` in both modes and prints
`PASS` or `FAIL`. CI runs the same script, so a local `PASS` and a green
`docs-checks` job mean the same thing.
