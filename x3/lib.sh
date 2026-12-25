# Shared by the steps of the update job. Runs on Linux and macOS.
set -euo pipefail
X3="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PATCH="$X3/3x.patch"
UPSTREAM="${UPSTREAM:-https://github.com/sunnypilot/sunnypilot}"
UPSTREAM_BRANCH="${UPSTREAM_BRANCH:-staging}"
MINE="${MINE:-pixelpilot}"

fail() { echo "::error::$*" >&2; exit 1; }
is_sha() { [[ "$1" =~ ^[0-9a-f]{40}$ ]]; }
patch_id() { python3 -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest()[:12])' "$PATCH"; }
# what the published branch was made from. It is a line in its commit message
stamp() { echo "x3-build: $1 $(patch_id)"; }
output() { echo "$1=$2"; [ -z "${GITHUB_OUTPUT:-}" ] || echo "$1=$2" >> "$GITHUB_OUTPUT"; }
