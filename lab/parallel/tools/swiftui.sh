#!/bin/bash
# swiftui.sh TREE [UP]: our SwiftUI into a combined tree, which combined-tree.sh's merge of patches doesn't bring: it isn't a patch but a history of its own (stack/bundles), and what it needs of its
# sister projects (attribute graph, drawing engine) is unfinished/rebase-*/swiftui-support.patch.xz. Upstream's own changes since then are merged in; what merged.tar.xz has of these folders lies over it.
# UP: the upstream commit of the tree. Two minutes, 400 MB in ${WORK:-TREE.swiftui}, which can go afterwards.
set -euo pipefail
tree=$(cd "${1:?a combined tree}" && pwd -P); up=${2:-92d42acb50ed5afbf5acccca05966a66a003719c}; dev=$(cd "$(dirname "$0")/../.." && pwd -P); work=${WORK:-$tree.swiftui}
pins=$(echo "$dev"/unfinished/rebase-*); base=$(sed -nE 's/.*`([0-9a-f]{40})`.*/\1/p' "$pins/README.md" | head -1); mkdir -p "$work"; ext=$tree/src/external
sisters=(OpenAttributeGraph OpenCoreGraphics OpenObservation OpenRenderBox)
# which commit of each part belongs to a commit of Darling
[[ -d $work/darling ]] || git init -q "$work/darling"
git -C "$work/darling" fetch -q --depth 1 --filter=blob:none https://github.com/darlinghq/darling.git "$up"; git -C "$work/darling" fetch -q --depth 1 --filter=blob:none https://github.com/darlinghq/darling.git "$base"
pin() { git -C "$work/darling" rev-parse "$1:src/external/$2"; }

h=$work/OpenSwiftUI; theirs=$(pin "$up" OpenSwiftUI)
[[ -d $h ]] || git clone -q --no-checkout https://github.com/OpenSwiftUIProject/OpenSwiftUI "$h"
git -C "$h" fetch -q https://github.com/darlinghq/OpenSwiftUI '+refs/heads/*:refs/remotes/darlinghq/*' '+refs/pull/*/head:refs/remotes/darlinghq-pr/*'
git -C "$h" fetch -q "$dev/stack/bundles/OpenSwiftUI-merged.bundle" +ours:ours; git -C "$h" fetch -q "$dev/stack/bundles/OpenSwiftUI-with-authors.bundle" +with-authors:with-authors
said=$(git -C "$h" merge-tree --write-tree --name-only --no-messages with-authors "$theirs") || true
rm -rf "$work/out"; mkdir -p "$work/out"; git -C "$h" archive "$(head -1 <<< "$said")" Sources | tar x -C "$work/out"
# where both sides changed the same place they had written the same thing (pictures of a bundle, found with AppKit): ours stands, the whole file
tail -n +2 <<< "$said" | while read -r file; do [[ -z $file ]] || { git -C "$h" show "with-authors:$file" > "$work/out/$file"; echo "ours: $file"; }; done
# only what differs is written, so that a build does no more than it must
lay() { python3 - "$@" <<'P'
import os, shutil, sys
from pathlib import Path
a, b = map(Path, sys.argv[1:3]); there = lambda top: {p.relative_to(top) for p in top.rglob("*") if p.is_symlink() or p.is_file()}
same = lambda p, q: p.is_symlink() and q.is_symlink() and os.readlink(p) == os.readlink(q) or not p.is_symlink() and not q.is_symlink() and q.is_file() and p.read_bytes() == q.read_bytes()
for f in there(a):
    if same(a / f, b / f): continue
    (b / f).parent.mkdir(parents=True, exist_ok=True); (b / f).unlink(missing_ok=True); shutil.copy2(a / f, b / f, follow_symlinks=False); os.utime(b / f, follow_symlinks=False)
if len(sys.argv) == 3:
    for f in there(b) - there(a):
        if f.parts[0] != "Checkouts": (b / f).unlink()  # submodules of the submodule: Swift's own headers
P
}
rm -rf "$work/new-swiftui"; cp -a "$work/out/Sources" "$work/new-swiftui"

rm -rf "$work/new"; mkdir -p "$work/new"
for m in "${sisters[@]}"; do
  c=$(pin "$base" "$m"); [[ -d $work/$m.git ]] || git init -q --bare "$work/$m.git"
  git -C "$work/$m.git" fetch -q --depth 1 "https://github.com/darlinghq/$m.git" "$c"; mkdir "$work/new/$m"; git -C "$work/$m.git" archive "$c" | tar x -C "$work/new/$m"
done
xz -dc "$pins/swiftui-support.patch.xz" | patch -d "$work/new" -p1 -s --no-backup-if-mismatch
mkdir -p "$work/new/OpenSwiftUI"; mv "$work/new-swiftui" "$work/new/OpenSwiftUI/Sources"
mkdir -p "$work/new/x"; tar -xJf "$dev/unfinished/in-work/merged.tar.xz" -C "$work/new/x"
for m in "${sisters[@]}" OpenSwiftUI; do [[ ! -d $work/new/x/src/external/$m ]] || cp -a "$work/new/x/src/external/$m/." "$work/new/$m/"; done
for m in "${sisters[@]}"; do lay "$work/new/$m" "$ext/$m"; done
lay "$work/new/OpenSwiftUI/Sources" "$ext/OpenSwiftUI/Sources"; [[ ! -d $work/new/OpenSwiftUI/tests ]] || lay "$work/new/OpenSwiftUI/tests" "$ext/OpenSwiftUI/tests" keep
echo "SwiftUI: $(find "$ext/OpenSwiftUI/Sources" -name '*.swift' | wc -l) Swift files, with-authors $(git -C "$h" rev-parse --short with-authors) and upstream ${theirs:0:8}"
