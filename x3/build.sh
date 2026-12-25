#!/usr/bin/env bash
# Makes the commit for your 3X: sunnypilot's staging plus the patch.
# usage: build.sh <staging commit> <new folder>
source "$(dirname "$0")/lib.sh"
staging="$1"; out="$2"
is_sha "$staging" || fail "not a commit: $staging"
[ ! -e "$out" ] || fail "$out is already there"
git init -q "$out"; cd "$out"
git config core.autocrlf false
git fetch -q --depth 1 "$UPSTREAM" "$staging"
git checkout -q -B "$MINE" FETCH_HEAD

[ -f prebuilt ] || fail "staging is not prebuilt any more, so a 3X would have to compile it"
git apply --index --whitespace=nowarn --exclude='*/tests/*' "$PATCH" || fail "the patch does not fit this version of sunnypilot. Your 3X stays on the last one that did"

# only the interface, and only python: nothing here may touch the driving code or anything compiled
changed="$(git diff --cached --name-only)"
[ -n "$changed" ] || fail "the patch changed nothing"
while IFS= read -r file; do
  case "$file" in
    openpilot/selfdrive/ui/*.py | openpilot/system/ui/*.py | openpilot/sunnypilot/selfdrive/ui/*.py) ;;
    *) fail "the patch touches $file, which is not part of the interface" ;;
  esac
  python3 -c 'import ast,sys; ast.parse(open(sys.argv[1], encoding="utf-8").read(), sys.argv[1])' "$file" || fail "$file is not valid python"
done <<< "$changed"

export GIT_AUTHOR_NAME="x3 updater" GIT_AUTHOR_EMAIL="x3-updater@users.noreply.github.com"
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
version="$(git log -1 --format=%B FETCH_HEAD | head -1)"
# one commit without a history, like sunnypilot's own staging: there is nothing missing that GitHub could refuse it for
commit="$(git commit-tree "$(git write-tree)" -m "$version + comma 3X screens" -m "$(stamp "$staging")")"
git reset -q --hard "$commit"
echo "built $(git rev-parse HEAD) on $staging"
