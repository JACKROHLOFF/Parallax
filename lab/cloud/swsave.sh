#!/bin/bash
# swsave.sh ["MESSAGE"]: saves what was changed in the merged SwiftUI (src/darling-work/src/external/OpenSwiftUI/Sources): into its own history (upstream-watch/with-authors)
# and from there into the bundle in this repository. The other direction is swsync.sh. advance.sh cut does this first.
source "${LAB:-/srv/lab}/cloud-env.sh"
set -euo pipefail
history=$LAB/upstream-watch/with-authors bundle=$R/lab/stack/bundles/OpenSwiftUI-with-authors.bundle new=$LAB/scratch/swsave.bundle
[[ $(git -C "$history" branch --show-current) == with-authors ]] || { echo "$history isn't on with-authors"; exit 1; }
python3 - "$LAB/src/darling-work/src/external/OpenSwiftUI/Sources" "$history/Sources" "$LAB/nix-roots-source/src/external/OpenSwiftUI/Sources" <<'P'
import shutil, sys
from pathlib import Path
work, history, base = map(Path, sys.argv[1:])
files = lambda top: {p.relative_to(top) for p in top.rglob("*") if p.is_file()}
have, want = files(history), files(work)
if len(want) < 500: sys.exit(f"only {len(want)} files in {work}: nothing done")
for p in sorted(want):
    text = (work / p).read_bytes()
    if p in have and (history / p).read_bytes() == text: continue
    # Files that only Darling's own older copy has were never part of the merge.
    if p not in have and (base / p).exists() and (base / p).read_bytes() == text: continue
    (history / p).parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(work / p, history / p); print("changed", p)
for p in sorted(have - want): (history / p).unlink(); print("gone", p)
P
git -C "$history" add -A Sources
if git -C "$history" diff --cached --quiet; then echo "SwiftUI: nothing new"; else git -C "$history" -c user.name=lab -c user.email=lab@localhost commit -qm "${1:-Changes of the lab}"; fi
if ! git bundle list-heads "$bundle" | grep -q "$(git -C "$history" rev-parse with-authors)"; then
  git -C "$history" bundle create -q "$new" with-authors --not ours "$(git -C "$history" merge-base with-authors origin/main)"; mv "$new" "$bundle"; echo "saved in ${bundle##*/}"
fi
