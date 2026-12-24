#!/usr/bin/env bash
# Replaces the branch your 3X installs. The old one is kept as <branch>-previous.
# usage: publish.sh <built folder> <url of your fork>
source "$(dirname "$0")/lib.sh"
cd "$1"; fork="$2"
old="$(git ls-remote "$fork" "refs/heads/$MINE" | awk '{print $1}')"
if [ -n "$old" ]; then
  git fetch -q --depth 1 "$fork" "$old"
  git push -q --no-verify -f "$fork" "$old:refs/heads/$MINE-previous"
fi
# only if nobody changed it in the meantime
git push -q --no-verify --force-with-lease="refs/heads/$MINE:$old" "$fork" "HEAD:refs/heads/$MINE"
echo "published $(git rev-parse HEAD) as $MINE"
