#!/bin/bash
# keep.sh WORLD [SINCE]: puts the source files of a world that changed since SINCE (default: when the world was joined with upstream) into unfinished/in-work/WORLD.tar.xz, to be committed: work that no cut of the source holds yet.
# Back again: tar -xJf .../WORLD.tar.xz -C TREE
source "${LAB:-/srv/lab}/cloud-env.sh"; set -euo pipefail
world=${1:?a world}; since=${2:-}; tree=$LAB/worlds/$world/src; out=$R/lab/unfinished/in-work/$world.tar.xz
mark=$(mktemp); trap 'rm -f "$mark" "$mark.list"' EXIT
if [[ -n $since ]]; then touch -d "$since" "$mark"; else touch -r "$LAB/worlds/$world/conflicts.txt" "$mark"; fi
cd "$tree"
find . -newer "$mark" \( -type f -o -type l \) -size -900k ! -path "*/.git/*" ! -path "*/__pycache__/*" ! -name "*.dylib" ! -name "*.o" -print0 | sort -z > "$mark.list"
mkdir -p "$(dirname "$out")"
tar --null -T "$mark.list" --owner=0 --group=0 -cJf "$out"
echo "$(tr -cd '\0' < "$mark.list" | wc -c) files, $(stat -c %s "$out") bytes in $out"
