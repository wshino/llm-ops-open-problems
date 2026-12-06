#!/usr/bin/env bash
# Runs every bin/check-*.py on the working tree and on the commit that carried its weed.
set -uo pipefail
shopt -s nullglob

status=0
for check in bin/check-*.py; do
  echo "== $check"
  python3 "$check" || status=1
  python3 "$check" --history || status=1
done

if [ "$status" -eq 0 ]; then
  echo "PASS"
else
  echo "FAIL"
fi
exit "$status"
