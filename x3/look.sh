#!/usr/bin/env bash
# Is there anything new? Prints needed, staging (the commit to build on) and source (the one it was made from).
# usage: look.sh <url of your fork>
source "$(dirname "$0")/lib.sh"
fork="$1"
work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT
git init -q "$work"; cd "$work"

git fetch -q --depth 1 --filter=tree:0 "$UPSTREAM" "refs/heads/$UPSTREAM_BRANCH" || fail "could not read sunnypilot's $UPSTREAM_BRANCH"
staging="$(git rev-parse FETCH_HEAD)"
source_commit="$(git log -1 --format=%B FETCH_HEAD | sed -n 's/^master commit: *\([0-9a-f]*\).*$/\1/p' | head -1)"
is_sha "$source_commit" || fail "staging no longer says which source it was made from, so it cannot be tested"

needed=true
if [ -n "$(git ls-remote "$fork" "refs/heads/$MINE")" ]; then
  git fetch -q --depth 1 --filter=tree:0 "$fork" "refs/heads/$MINE"
  if git log -1 --format=%B FETCH_HEAD | grep -qxF "$(stamp "$staging")"; then needed=false; fi
fi
[ "${FORCE:-false}" != true ] || needed=true
output needed "$needed"
output staging "$staging"
output source "$source_commit"
