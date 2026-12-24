#!/usr/bin/env bash
# Is what was tested the same as what goes on the 3X? Compares every python file the two have in common.
# usage: same.sh <built folder> <tested source folder, patched and with the patch added to the index>
source "$(dirname "$0")/lib.sh"
list() { git -C "$1" ls-files -s -- 'openpilot/*.py' | awk '{print $4, $2}' | LC_ALL=C sort; }
built="$(mktemp)"; tested="$(mktemp)"; trap 'rm -f "$built" "$tested"' EXIT
list "$1" > "$built"; list "$2" > "$tested"
missing="$(LC_ALL=C join -v 1 "$built" "$tested" | awk '{print $1}')"
[ -z "$missing" ] || fail "not in the tested source: $missing"
different="$(LC_ALL=C join "$built" "$tested" | awk '$2 != $3 {print $1}')"
[ -z "$different" ] || fail "tested with another version of: $different"
echo "$(wc -l < "$built" | tr -d ' ') python files are the same as the tested ones"
