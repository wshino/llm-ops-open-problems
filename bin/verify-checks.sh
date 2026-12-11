#!/usr/bin/env bash
# Runs every bin/check-*.py on the working tree and on the commit that carried its weed.
set -uo pipefail
shopt -s nullglob

checks=(bin/check-*.py)
if [ ${#checks[@]} -eq 0 ]; then
  echo "FAIL no bin/check-*.py; this suite would pass without checking anything"
  exit 1
fi

status=0
for check in "${checks[@]}"; do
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
