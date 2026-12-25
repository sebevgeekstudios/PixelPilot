#!/usr/bin/env bash
# Runs the patch's own tests and opens the real screens. Run it in the patched source, with its environment on.
source "$(dirname "$0")/lib.sh"
export PYTHONPATH="$PWD"
modules=()
while IFS= read -r file; do
  modules+=("$(echo "${file%.py}" | tr / .)")
done < <(sed -n 's|^+++ b/\(openpilot/.*/tests/test_.*\.py\)$|\1|p' "$PATCH")
[ "${#modules[@]}" -gt 0 ] || fail "found no tests in the patch"
# the three do not need each other, so they run side by side. Each has its own output, shown when all are done
out="$(mktemp -d)"
timeout_cmd=(); command -v timeout > /dev/null && timeout_cmd=(timeout 300)
python -m unittest "${modules[@]}" > "$out/tests" 2>&1 & tests=$!
${timeout_cmd[@]+"${timeout_cmd[@]}"} python -u "$X3/check_parked.py" > "$out/parked" 2>&1 & parked=$!
${timeout_cmd[@]+"${timeout_cmd[@]}"} python -u "$X3/check_driving.py" > "$out/driving" 2>&1 & driving=$!
bad=""
wait "$tests" || bad="a test failed"
wait "$parked" || bad="the parked screens did not come up as they should"
wait "$driving" || bad="the driving screens did not come up as they should"
cat "$out/tests" "$out/parked" "$out/driving"
rm -r "$out"
[ -z "$bad" ] || fail "$bad"
