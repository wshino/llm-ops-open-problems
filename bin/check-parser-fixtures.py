#!/usr/bin/env python3
"""Fail when a bin/check-*.py misreads real prose or lets a bad line through.

Mistake: A check flagged clean prose or missed a bad variant because it matched text loosely
"""

import subprocess
import sys
import tempfile
from pathlib import Path

import check_support

CHECKS_DIR = Path(__file__).resolve().parent
HISTORY_CASES = [
    ("5a29a9e", "bin/check-post-examples.py"),
    ("f920f86", "bin/check-readme-problem-list.py"),
    ("c8b06da", "bin/check-readme-problem-list.py"),
    ("7ccd895", "bin/check-unused-code.py"),
]
SPECS = {
    "check-unused-code.py": [
        (
            "used name bound in with",
            0,
            "with open(\"x\") as handle:\n    print(handle)\n",
        ),
        (
            "unused name bound in with",
            1,
            "with open(\"x\") as handle:\n    pass\n",
        ),
        (
            "unused name bound in except",
            1,
            "try:\n    pass\nexcept ValueError as err:\n    pass\n",
        ),
        (
            "unused name bound in a nested with",
            1,
            "if True:\n    with open(\"x\") as nested:\n        pass\n",
        ),
        (
            "unused name bound by walrus",
            1,
            "if (value := 1):\n    pass\n",
        ),
    ],
    "check-post-examples.py": [
        (
            "personal post with 今週の in a sentence",
            0,
            "```\n最近困っていること。今週の作業で詰まった。\nissue 立てたので知見ある人いたら\nhttps://github.com/wshino/llm-ops-open-problems/issues/1\n```\n",
        ),
        (
            "digest heading 週次まとめ",
            1,
            "```\n週次まとめ\nhttps://github.com/wshino/llm-ops-open-problems/issues/1\n```\n",
        ),
        (
            "call to action inside an example",
            1,
            "```\nissue 立てたのでぜひ見てください\nhttps://github.com/wshino/llm-ops-open-problems/issues/1\n```\n",
        ),
        (
            "banned words only in prose outside examples",
            0,
            "呼びかけは「ぜひ」「お気軽に」を使わない。今週の未解決問題のような見出しも書かない。\n\n```\n困っているので issue 立てた\nhttps://github.com/wshino/llm-ops-open-problems/issues/1\n```\n",
        ),
    ],
    "check-readme-problem-list.py": [
        (
            "bold paragraph under the problems heading",
            0,
            "# t\n\n## いま挙がっている問題\n\n**注意** 一覧は issue を参照。\n",
        ),
        (
            "thematic break under the problems heading",
            0,
            "# t\n\n## いま挙がっている問題\n\n* * *\n\nissue を参照。\n",
        ),
        (
            "linkless bullet under the problems heading",
            1,
            "# t\n\n## いま挙がっている問題\n\n- 問題A\n",
        ),
        (
            "numbered list under the problems heading",
            1,
            "# t\n\n## いま挙がっている問題\n\n1. 問題A\n",
        ),
    ],
}


def run_cases(script, cases, tmp):
    mismatches = []
    for name, expect, text in cases:
        fixture = Path(tmp) / "fixture.md"
        fixture.write_text(text, encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(script), "--file", str(fixture)],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        if result.returncode != expect:
            mismatches.append(f"{script.name}: {name}: expected exit {expect}, got {result.returncode}")
    return mismatches


def main():
    args = check_support.parse_mode_args()

    if args.history:
        with tempfile.TemporaryDirectory() as tmp:
            failures = []
            for revision, target in HISTORY_CASES:
                text = check_support.read_history(revision, target)
                if text is None:
                    return 1
                old = Path(tmp) / Path(target).name
                old.write_text(text, encoding="utf-8")
                mismatches = run_cases(old, SPECS[old.name], tmp)
                if not mismatches:
                    failures.append(f"{revision}:{target} passes every fixture; this check no longer catches its weed")
                else:
                    print(f"ok {revision}:{target} fails {len(mismatches)} fixture case(s)")
            for line in failures:
                print(f"FAIL {line}")
            return 1 if failures else 0

    if args.file:
        script = Path(args.file)
        cases = SPECS.get(script.name)
        if cases is None:
            print(f"FAIL {script} has no fixture cases; expected one of {', '.join(sorted(SPECS))}")
            return 1
        targets = [script]
    else:
        targets = [CHECKS_DIR / name for name in SPECS]
        missing = [str(path) for path in targets if not path.exists()]
        if missing:
            print(f"FAIL missing check script(s): {', '.join(missing)}")
            return 1

    with tempfile.TemporaryDirectory() as tmp:
        mismatches = []
        for script in targets:
            mismatches.extend(run_cases(script, SPECS[script.name], tmp))
    for line in mismatches:
        print(line)
    if mismatches:
        print(f"\n{len(mismatches)} fixture mismatch(es). Fix the check's parsing, not the fixture.")
        return 1
    print(f"ok {len(targets)} check(s) pass all parser fixtures")
    return 0


if __name__ == "__main__":
    sys.exit(main())
