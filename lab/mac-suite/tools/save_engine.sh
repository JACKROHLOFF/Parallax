#!/usr/bin/env bash
# save_engine.sh: the attribute engine as it is in src/darling-work, into the repository (lab/unfinished/attribute-engine):
# every file of OpenAttributeGraph that is new or changed, and the names of those that are gone in REMOVED.
set -euo pipefail
. "$(dirname "$0")/env.sh"
new=$LAB/src/darling-work/src/external/OpenAttributeGraph old=$LAB/src/darling-patched/src/external/OpenAttributeGraph
to=$LAB/src/work/lab/unfinished/attribute-engine
rm -rf "$to/Sources" "$to/Tests"
( cd "$new" && find Sources Tests -type f ) | sort | while read -r f; do
  cmp -s "$new/$f" "$old/$f" || install -Dm644 "$new/$f" "$to/$f"
done
comm -23 <(cd "$old" && find Sources Tests -type f | sort) <(cd "$new" && find Sources Tests -type f | sort) > "$to/REMOVED"
echo "$(find "$to/Sources" "$to/Tests" -type f | wc -l) files saved, $(wc -l < "$to/REMOVED") gone: $(tr '\n' ' ' < "$to/REMOVED")"
