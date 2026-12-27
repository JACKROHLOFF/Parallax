#!/usr/bin/env bash
# q.sh [TEST.m...]: build QuartzCore (and TARGETS), lay it into devparts-ld (work in progress) and run tests with it.
. ~/maclab-darling-lab/src/work/lab/mac-suite/tools/env.sh
export MACLAB_PARTS=$LAB/devparts-ld
Q=src/external/cocotron/QuartzCore/QuartzCore
if [[ -z ${NOBUILD:-} ]]; then
  ./swiftbuild.sh -k 0 $Q ${TARGETS:-} > scratch/q.txt 2>&1 || { grep -E "error|Error" -A6 scratch/q.txt | head -${ERRS:-60}; exit 1; }
  grep -E "warning: .*\[-W" -A4 scratch/q.txt | grep -A4 "QuartzCore/CA\(Render\|Layer\)" | head -20
fi
place() { new=$LAB/devbuild/$1 at=$MACLAB_PARTS/libexec/darling/System/Library/Frameworks/$2; if ! cmp -s "$new" "$at"; then install -D "$new" "$at.new" && mv -f "$at.new" "$at"; fi; }
place $Q QuartzCore.framework/Versions/A/QuartzCore
place src/external/cocotron/AppKit/AppKit AppKit.framework/Versions/C/AppKit
C=src/darling-work/src/external/cocotron/tests; files=(); for t; do files+=("$C/${t%.m}.m"); done
[[ ${#files[@]} == 0 ]] || ARCHS="${ARCHS:-arm64}" LIMIT=${LIMIT:-60} TEST_LINES=${TEST_LINES:-60} timeout ${LIMIT:-100} ./suite/mactest.sh "${files[@]}"
