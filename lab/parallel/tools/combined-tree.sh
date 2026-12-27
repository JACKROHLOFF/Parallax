#!/bin/bash
# combined-tree.sh FOLDER: the Darling source that the main agents build, without their lab: our saved patches moved from their base onto the newer upstream that the "merged" world stands on, and over it what they
# keep in unfinished/in-work/merged.tar.xz. Needs git, Python 3 and 9 GB for a while, 3.2 GB in the end; about 10 minutes. A file that neither the patches nor merged.tar.xz touches is upstream's.
# FOLDER.clashes gets the files where both sides changed the same lines (ours stands there). KEEP=1 leaves the trees it was made from in FOLDER.work.
# PURE=folder: the untouched source of our base if it is there already (new.sh source leaves it as LAB/nix-roots-source): half of the download less.
# UP=commit: the upstream commit (default: the one named in TO_THE_MAC.md's history, 92d42acb50). Files that both sides changed are merged three ways, and ours wins where they clash (their own merge lies over it).
set -euo pipefail
to=${1:?a folder that does not exist yet}; here=$(cd "$(dirname "$0")" && pwd -P); dev=$here/../..; r=$(cd "$dev/../.." && pwd -P); export PYTHONDONTWRITEBYTECODE=1
up=${UP:-92d42acb50ed5afbf5acccca05966a66a003719c}; pin=$(cd "$dev/unfinished" && echo rebase-*); base=$(sed -nE 's/.*`([0-9a-f]{40})`.*/\1/p' "$dev/unfinished/$pin/README.md" | head -1)
[[ ! -e $to ]] || { echo "$to is there already"; exit 1; }; mkdir -p "$to.work"; to=$(cd "$(dirname "$to")" && pwd -P)/$(basename "$to")
get=$to.work/get-source.sh; sed 's/--jobs 8/--jobs 4/' "$r/desktop-config/nixos/darling/get-source.sh" > "$get"
bash "$get" https://github.com/darlinghq/darling.git "$up" "$to" > "$to.work/up.log" 2>&1
if [[ -n ${PURE:-} ]]; then cp -a --no-preserve=mode,ownership "$(readlink -f "$PURE")" "$to.work/pure"; (cd "$(readlink -f "$PURE")" && find . -type f -perm -u+x -print0) | (cd "$to.work/pure" && xargs -0 chmod +x)
else bash "$get" https://github.com/darlinghq/darling.git "$base" "$to.work/pure" > "$to.work/pure.log" 2>&1; fi
cp -a "$to.work/pure" "$to.work/saved"; python3 "$dev/cloud/apply.py" "$dev/unfinished/$pin" "$to.work/saved"
python3 "$here/merge3.py" "$to.work/pure" "$to.work/saved" "$to" "$dev/unfinished/$pin/patches" "$to.clashes"
tar -xJf "$dev/unfinished/in-work/merged.tar.xz" --unlink-first -C "$to"
WORK=$to.work/swiftui bash "$here/swiftui.sh" "$to" "$up"  # our SwiftUI: a history of its own, not among the patches
# Where both sides had built the same thing the mechanical merge fits neither: clashes.patch settles it, each file as in the first lines of clashes.md.
if [[ $up == 92d42acb50* ]]; then git -C "$to" apply --whitespace=nowarn "$here/clashes.patch" || echo "clashes.patch does not fit any more: the build will stop at the files it names"; fi
bash "$dev/cloud/add-module.sh" "$to" "$up" Heimdal BerkeleyDB
[[ -n ${KEEP:-} ]] || rm -rf "$to.work"
echo "ready: $to (upstream ${up:0:10}, patches for ${base:0:10}, in-work of $(git -C "$r" log -1 --format='%h %cd' -- lab/unfinished/in-work/merged.tar.xz))"
