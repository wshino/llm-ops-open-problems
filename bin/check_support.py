#!/usr/bin/env python3
"""Shared --file/--history CLI and git-history helpers for bin/check-*.py."""

import argparse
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
