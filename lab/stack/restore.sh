#!/usr/bin/env bash
# restore.sh FOLDER [NAME...]: our branches from bundles/ on top of the public repositories (read-only clones, nothing is sent).
# Branches: maclab = the pinned nightly + one commit per patch; next = the same on Darling's master of 22 December 2026;
# head = on each part's newest main (conflicts left in some, see ../../DARLING_HANDOFF.md). OpenSwiftUI-merged: ours (all open pull requests + our work, authors kept), upstream-all.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); to=$1; shift; mkdir -p "$to"; names=("$@"); [[ $# -gt 0 ]] || names=($(cd "$here/bundles" && ls *.bundle | sed 's/\.bundle$//'))
for n in "${names[@]}"; do
  case $n in OpenSwiftUI-merged) url=OpenSwiftUI;; darling) url=darling;; OpenSwiftUI|indium|mslc|darlingserver|darling-dmg) url=$n;; *) url=darling-$n;; esac
  [[ -d $to/$n ]] || git clone -q --no-checkout --filter=blob:none "https://github.com/darlinghq/$url" "$to/$n"
  git -C "$to/$n" fetch -q "$here/bundles/$n.bundle" '+refs/heads/*:refs/heads/*'
  git -C "$to/$n" config user.name lab; git -C "$to/$n" config user.email lab@localhost
  echo "$n: $(git -C "$to/$n" for-each-ref --format='%(refname:short) %(objectname:short)' refs/heads | tr '\n' ' ')"
done
