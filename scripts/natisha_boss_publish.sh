#!/usr/bin/env bash
set -euo pipefail
snapshot="$(realpath "$1")"
test -s "$snapshot"
branch=natisha-boss-live
ref="refs/heads/$branch"
# Only update the dedicated data branch. No force push, no edits to main.
git config user.name 'github-actions[bot]'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
status=0
git ls-remote --exit-code --heads origin "$ref" >/dev/null || status=$?
case "$status" in
  0) git fetch --no-tags origin "$ref"; git switch --detach FETCH_HEAD
     # Stop instead of overwriting a pre-existing branch of a different purpose.
     if [[ "$(git ls-tree --name-only HEAD)" != "boss-timer.json" ]]; then
       echo "Unexpected files on dedicated data branch; refusing to modify." >&2; exit 1
     fi
     ;;
  2) git switch --orphan "$branch" ;;
  *) exit "$status" ;;
esac
cp "$snapshot" boss-timer.json
git add -- boss-timer.json
if git diff --cached --quiet; then exit 0; fi
git commit -m "Update public BOSS snapshot"
git push origin "HEAD:$ref"
