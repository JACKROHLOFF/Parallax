#!/bin/bash
# install.sh TREE [NUMBER...]: puts the service bridges into a combined Darling source tree: libdarlingservices as src/libdarlingservices (new files only) and patches/*.patch (one cause each, or only the numbers given; 01 is always
# needed). Every patch is tried before anything is written, so that a tree is either whole or untouched. UNDO=1 takes them out again.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P); tree=$(cd "${1:?the Darling tree}" && pwd -P); shift
patches=("$here"/patches/*.patch)
if [[ $# -gt 0 ]]; then patches=("$here"/patches/01-*.patch); for n; do [[ $n = 01 ]] || patches+=("$here"/patches/"$n"-*.patch); done; fi
cd "$tree"; export GIT_CEILING_DIRECTORIES=$(dirname "$tree") GIT_DIR=/dev/null
if [[ -n ${UNDO:-} ]]; then for ((i = ${#patches[@]} - 1; i >= 0; i--)); do git apply -R "${patches[i]}"; done; rm -rf src/libdarlingservices; echo "taken out"; exit; fi
for p in "${patches[@]}"; do git apply --check "$p" || { echo "$(basename "$p") doesn't fit this tree; nothing was changed" >&2; exit 1; }; done
for p in "${patches[@]}"; do git apply "$p"; echo "$(basename "$p")"; done
rm -rf src/libdarlingservices; cp -r "$here/libdarlingservices" src/libdarlingservices
echo "src/libdarlingservices: $(find src/libdarlingservices -type f | wc -l) files"
