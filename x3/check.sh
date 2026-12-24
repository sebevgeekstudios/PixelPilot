#!/usr/bin/env bash
# Runs the patch's own tests and opens the real screens. Run it in the patched source, with its environment on.
source "$(dirname "$0")/lib.sh"
export PYTHONPATH="$PWD"
modules=()
while IFS= read -r file; do
  modules+=("$(echo "${file%.py}" | tr / .)")
done < <(sed -n 's|^+++ b/\(openpilot/.*/tests/test_.*\.py\)$|\1|p' "$PATCH")
[ "${#modules[@]}" -gt 0 ] || fail "found no tests in the patch"
python -m unittest "${modules[@]}" || fail "a test failed"
for screen in parked driving; do
  timeout_cmd=(); command -v timeout > /dev/null && timeout_cmd=(timeout 300)
  ${timeout_cmd[@]+"${timeout_cmd[@]}"} python "$X3/check_$screen.py" || fail "the $screen screens did not come up as they should"
done
