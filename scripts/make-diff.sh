#!/bin/bash
# Writes patches/renpy-<tag>.diff: every file in engine/renpy against the
# same file of upstream Ren'Py.
set -euo pipefail
source "$(dirname "$0")/env.sh"

UP="$WORK/renpy-upstream"
[ -d "$UP" ] || git -c advice.detachedHead=false clone -q --depth 1 --branch "$RENPY_TAG" https://github.com/renpy/renpy.git "$UP"

out="$REPO/patches/renpy-$RENPY_TAG.diff"
: > "$out"
( cd "$REPO/engine/renpy" && find . -type f | sed 's#^\./##' | LC_ALL=C sort ) | while read -r f; do
  old="$UP/$f"; [ -f "$old" ] || old=/dev/null
  diff -u --label "a/$f" --label "b/$f" "$old" "$REPO/engine/renpy/$f" >> "$out" || true
done
( cd "$UP" && git apply --check --stat "$out" )
echo "written: $out"
