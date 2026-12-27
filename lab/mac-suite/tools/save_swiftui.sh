#!/usr/bin/env bash
# save_swiftui.sh "MESSAGE": the merged SwiftUI as it is in src/darling-work becomes a commit on its branch `ours` (upstream-watch/ours), and
# lab/stack/bundles/OpenSwiftUI-merged.bundle is written again. The `//  ID:` lines that say where a file's knowledge came from must stay as they are.
set -euo pipefail
. "$(dirname "$0")/env.sh"
from=$LAB/src/darling-work/src/external/OpenSwiftUI to=$LAB/upstream-watch/ours bundle=$LAB/src/work/lab/stack/bundles/OpenSwiftUI-merged.bundle
for part in Sources Tests; do
  ( cd "$from" && find $part -type f ) | while read -r f; do cmp -s "$from/$f" "$to/$f" || install -Dm644 "$from/$f" "$to/$f"; done
  comm -13 <(cd "$from" && find $part -type f | sort) <(cd "$to" && find $part -type f | sort) | while read -r f; do rm "$to/$f"; done
done
if git -C "$to" diff -U0 | grep -E '^[-+]//  (ID|Audited)' ; then echo "a file's note of where it came from changed"; exit 1; fi
git -C "$to" add -A Sources Tests
git -C "$to" diff --cached --quiet && { echo "nothing new"; exit; }
git -C "$to" -c user.name=lab -c user.email=lab@localhost commit -q -m "$1"
git -C "$to" bundle create -q "$bundle" ours upstream-all --not origin/master
git -C "$to" log -1 --format='saved %h: %s'; git -C "$to" show --stat --format= | tail -4; ls -la "$bundle" | awk '{print $5, "bytes"}'
