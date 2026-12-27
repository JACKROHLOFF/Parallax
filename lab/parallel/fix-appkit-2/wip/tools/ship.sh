#!/bin/bash
# ship.sh NAME <<< head text: commits the tree's changes and writes the patch
. /srv/work/lane/env.sh; P=/srv/work//srv/parallax/lab/parallel/fix-appkit-2/patches; n=$(printf %02d $(( $(ls $P | wc -l) + 1 ))); head=$(cat)
if [[ $# -gt 1 ]]; then (cd $TREE; git add "${@:2}"); else git -C $TREE add -A src; fi; git -C $TREE -c user.name=lane -c user.email=lane@localhost commit -q -m "$1"; { echo "$head"; echo; git -C $TREE diff HEAD~1 HEAD; } > $P/$n-$1.patch; wc -c $P/$n-$1.patch
