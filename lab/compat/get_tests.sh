#!/bin/bash
# get_tests.sh FOLDER: the sources of Darling's own guest tests as our lab builds them: the public ones at the commits we use, with the
# tests that our patches add or change. Works on Linux and on a Mac (Bash 3.2). Prints one fingerprint for each part, to see that both sides ran the same.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); patches=$here/../../nixos/darling/patches; list=$here/../../nixos/darling-upstream.json; unfinished=$here/../unfinished
to=$1; mkdir -p "$to"
pin() { python3 -I -c 'import json, sys; print(json.load(open(sys.argv[1]))["tests"][sys.argv[2]])' "$here/pins.json" "$1"; }
for part in cocotron foundation corefoundation; do
  d=$to/$part; commit=$(pin "$part")
  git init -q "$d"; git -C "$d" remote add origin "https://github.com/darlinghq/darling-$part"
  git -C "$d" config remote.origin.promisor true; git -C "$d" config remote.origin.partialclonefilter blob:none
  git -C "$d" sparse-checkout set --no-cone '/tests/'
  git -C "$d" fetch -q --depth 1 --filter=blob:none origin "$commit"; git -C "$d" checkout -q FETCH_HEAD
  # Only the tests of each patch; the rest of the source isn't here.
  python3 -I -c '
import json, sys
for p in json.load(open(sys.argv[1]))["patches"]:
    if p["module"] == "src/external/" + sys.argv[2]: print(p["file"])' "$list" "$part" | while read -r file; do
    case $part/$file in foundation/*) grep -qx "$file" "$here/foundation-on-top.txt" || continue ;; esac
    git -C "$d" apply --whitespace=nowarn --include='tests/*' "$patches/$file" 2>/dev/null || echo "$part: tests of $file not applied" >&2
  done
  [[ $part != foundation ]] || git -C "$d" apply --whitespace=nowarn --include='tests/*' "$unfinished/swiftui-merge/foundation-on-75bcfe29.patch"
  echo "$part $(cd "$d/tests" && ls | LC_ALL=C sort | grep -E '\.[cmh]$' | while read -r f; do cat "$f"; done | shasum -a 256 | cut -c1-16)"
done
