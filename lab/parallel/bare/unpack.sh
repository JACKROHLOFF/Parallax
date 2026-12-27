#!/bin/bash
# unpack.sh PACK.tar.xz: lays down in TREE and WORK what pack.py packed; then new.sh. For a machine that has neither Darling's source nor cmake: from the pack to a running AppKit in about 3 minutes.
set -euo pipefail; here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P); TREE=${TREE:-$HOME/darling-tree} WORK=${WORK:-$HOME/bare-work}; mkdir -p "$TREE" "$WORK/cfg"; TREE=$(cd "$TREE" && pwd -P) WORK=$(cd "$WORK" && pwd -P)
[[ -z $(ls -A "$TREE") ]] || { echo "TREE=$TREE isn't empty" >&2; exit 2; }
xz -dc -T0 "$1" | tar -xf - -C "$TREE" --strip-components=1 --wildcards 'tree/*'; xz -dc -T0 "$1" | tar -xf - -C "$WORK" index.json lay.txt cfg; mv "$WORK/lay.txt" "$WORK/cfg/"
sed -i "s,@BARE@,$here,g; s,@TREE@,$TREE,g; s,@WORK@,$WORK,g" "$WORK/index.json" "$WORK/cfg/lay.txt" $(grep -rlE "@(BARE|TREE|WORK)@" "$WORK/cfg"); git -C "$TREE" init -q; printf '*.o\n' > "$TREE/.git/info/exclude"; git -C "$TREE" add -A; git -C "$TREE" -c user.name=bare -c user.email=bare@localhost commit -qm "Darling's source as packed"
echo "next: TREE=$TREE WORK=$WORK $here/new.sh; a repair is then: git -C $TREE diff"
