#!/bin/bash
# merge.sh TREE [SET...]: puts everything of the parallel effort into a combined Darling source tree, in the order that was tried: shaders services panels corpus repairs (or only the sets named). One line for each patch;
# a patch that doesn't fit is named and left out, and nothing of it is written. Again on the same tree it says "there already". No build is needed to try it; bare/README.md runs the result on Linux in 2 minutes.
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd -P); tree=$(cd "${1:?the Darling tree}" && pwd -P); shift; sets=" ${*:-shaders services panels corpus repairs} "; bad=0 list=$tree/.parallel-merged; export GIT_DIR=/dev/null  # the list names what is in, by content: later patches change lines of earlier ones, so the source alone can't tell
put() {  # PATCH [FOLDER in the tree]
    local at=$tree/${2:-} name=${1#"$here"/} sum how; sum=$(sha256sum < "$1" | cut -c1-16)
    grep -qs "^$sum" "$list" && { echo "there already   $name"; return; }
    cd "$at" && export GIT_CEILING_DIRECTORIES=$(dirname "$at")
    if git apply --check -R "$1" 2> /dev/null; then how="there already   $name"  # asked first: a patch that only adds lines fits again and again
    elif git apply --check "$1" 2> /dev/null; then git apply --whitespace=nowarn "$1" && how="in              $name"
    elif git apply --check -R -C1 "$1" 2> /dev/null; then how="there already   $name"
    elif git apply --check -C1 "$1" 2> /dev/null; then git apply -C1 --whitespace=nowarn "$1" 2> /dev/null && how="in              $name (one line of context: a neighbour changed the line beside it)"
    else echo "DOESN'T FIT     $name: $(git apply --check "$1" 2>&1 | head -1)"; bad=1; return; fi
    echo "$how"; echo "$sum  $name" >> "$list"
}
mslc=src/external/metal/deps/mslc
if [[ $sets = *" shaders "* ]]; then for p in "$here"/shaders/patches/*.patch "$here"/corpus/patches/mslc/*.patch; do put "$p" $mslc; done; fi
if [[ $sets = *" services "* ]]; then
    for n in 01 07 08 05 02 03 04 06; do put "$here"/services/patches/$n-*.patch; done
    rm -rf "$tree/src/libdarlingservices"; cp -r "$here/services/libdarlingservices" "$tree/src/libdarlingservices"
fi
if [[ $sets = *" panels "* ]]; then for p in "$here"/panels/patches/*.patch; do put "$p"; done; fi
if [[ $sets = *" corpus "* ]]; then for p in "$here"/corpus/patches/*.patch; do put "$p"; done; fi
if [[ $sets = *" repairs "* ]]; then for p in "$here"/repairs/*.patch; do put "$p"; done; fi
exit $bad
