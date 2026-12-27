#!/bin/bash
# try.sh LIBRARY[,LIBRARY...] [TEST...]: builds what changed, lays it into $LAB/parts-new (or PARTS=folder) and runs these guest tests: the short way round while one thing is worked on.
# LIBRARY: a name as put.sh knows it (AppKit, Foundation, CoreFoundation, QuartzCore, CoreGraphics, CoreText, Onyx2D, objc, libdispatch), or any build target.
source "${LAB:-/srv/lab}/cloud-env.sh"; cd "$LAB" || exit 1
set -uo pipefail
C=$R/lab/cloud P=${PARTS:-$LAB/parts-new} targets=() IFS=, ; read -ra names <<< "$1"; unset IFS; shift
for n in "${names[@]}"; do
  case $n in
    AppKit) targets+=(src/external/cocotron/AppKit/{AppKit,Wayland,X11});;  # its window backends are libraries of their own: a change in one went unnoticed otherwise
    CoreGraphics) targets+=(src/external/cocotron/CoreGraphics/CoreGraphics src/external/cocotron/CoreGraphics/Wayland.backend/Wayland src/external/cocotron/CoreGraphics/X11.backend/X11);;
    Onyx2D|QuartzCore|CoreText) targets+=("src/external/cocotron/$n/$n");;
    Foundation) targets+=(src/external/foundation/Foundation);;
    CoreFoundation) targets+=(src/external/corefoundation/CoreFoundation);;
    objc) targets+=(src/external/objc4/runtime/libobjc.A.dylib);;
    libdispatch) targets+=(src/external/libdispatch/libdispatch.dylib);;
    *) targets+=("$n");;
  esac
done
"$C/dev.sh" try -k0 "${targets[@]}" > scratch/try.out 2>&1
if ! grep -q "build ended 0" scratch/dev-try.log scratch/try.out; then grep -E " error: |[Uu]ndefined symbol|^FAILED|referenced from" -A4 scratch/dev-try.log | cut -c1-220 | head -40; exit 1; fi
echo "built after $SECONDS s"
PACKAGE=$(readlink -f builds/all95-lab/darling) tools/bin/python3 "$R/lab/mac-suite/tools/lay_built.py" "$LAB/devbuild" "$P" | grep -v 'a stand-in'
bash "$C/ours.sh" "$P"; bash "$C/links.sh" "$P"; chown -R lab "$P"; echo "laid after $SECONDS s"
# What is tested has to be what was built: a joined library that is older than one of its parts was left out by the build, and every result would be about the old one.
for t in "${targets[@]}"; do
  for part in "devbuild/$t"_{x86_64,arm64}; do
    [[ -e $part ]] || continue
    [[ $(stat -c %Z "devbuild/$t") -ge $(stat -c %Z "$part") ]] && cmp -s <(tail -c 65536 "devbuild/$t") <(tail -c 65536 "$part") || [[ -e devbuild/${t}_arm64 && -e devbuild/${t}_x86_64 ]] || { echo "STALE: $t is not made of $part"; exit 4; }
  done
done
(($#)) || exit 0  # only built and laid down
MACLAB_PARTS=$P "$C/t.sh" "$@" | cut -c1-400
