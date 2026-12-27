#!/bin/bash
# probe.sh NAME: builds mac-suite/suite/NAME.m as a library that is loaded into Mac programs, $LAB/probes/NAME.dylib, if it isn't there or older than its source.
# witness: what an app really does (farm.py); views: all windows and views (look.sh); pictures: how it makes its images (look.sh with WATCH=pictures); profile: where the time goes.
# seam: what crosses the border between an app and the system, and how macOS's answers are given to it (seam/).
source "${LAB:-/srv/lab}/cloud-env.sh"; cd "$LAB" || exit 1
source=$R/lab/mac-suite/suite/$1.m to=probes/$1.dylib; mkdir -p probes
[[ $1 != seam ]] || { source=$R/lab/seam/seam.m; export AND=$R/lab/seam/seam_asm.S; }
# atlas: which methods of the system each function of an app comes through (loop/atlas.py)
[[ $1 != atlas ]] || { source=$R/lab/mac-suite/suite/touched.c; export GUEST_FLAGS=-DATLAS=1; }
[[ -e $source ]] || { echo "no $source"; exit 2; }
new=; for f in "$source" ${AND:-} $(sed -n 's/^#include "\(.*\)"$/\1/p' "$source"); do [[ $f == /* ]] || f=${source%/*}/$f; [[ -e $to && ! $f -nt $to ]] || new=1; done  # what it includes counts too
[[ $new ]] || exit 0
DYLIB=1 BUILD=${BUILD:-$LAB/builds/all95-lab} "$LAB/suite/guest_build.sh" "${ARCH:-$(uname -m | sed s/aarch64/arm64/)}" "$to.new" 11.0 "$source" && mv "$to.new" "$to" && chmod a+rx "$to"
