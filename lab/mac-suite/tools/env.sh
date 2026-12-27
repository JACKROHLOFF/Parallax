# env.sh: source this first in every shell: . ~/maclab-darling-lab/src/work/lab/mac-suite/tools/env.sh
# LAB is the lab folder (default ~/maclab-darling-lab), S a folder for logs and scratch files that survives a restart.
LAB=$(readlink -f "${LAB:-$HOME/maclab-darling-lab}"); export LAB; cd "$LAB" || return 1
export S=${S:-$LAB/scratch}; mkdir -p "$S"
T=$LAB/src/work/lab/mac-suite/tools
export PATH=$PATH:$(readlink -f tools)/bin
export MACLAB_DARLING_TREE=$LAB/src/darling-work BUILD=${BUILD:-$LAB/builds/f18d89ed} MACLAB_PARTS=${MACLAB_PARTS-$LAB/devparts}
export LIMIT=${LIMIT:-150} WIDTH_SHOWN=${WIDTH_SHOWN:-220} LINES_SHOWN=${LINES_SHOWN:-60}
export O=$LAB/src/darling-work/src/external/OpenSwiftUI/Sources/OpenSwiftUI
last() { ls -dt runs/debug-drive-*/ | head -1; }
