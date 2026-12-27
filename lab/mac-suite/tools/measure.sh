#!/usr/bin/env bash
# measure.sh TAG [ROWS...]: tests/swiftui/measure.swift on both processors side by side (default 100 and 1000 rows), with the parts of MACLAB_PARTS.
. "$(dirname "$0")/env.sh"; tag=$1; shift; [[ $# -gt 0 ]] || set -- 100 1000
for a in ${ARCHS:-arm64 x86_64}; do for n; do
  ( ARCHS=$a TAG=$tag$n SAID=60 LIMIT=95 MACLAB_PASS="APP_ARGS ${WATCH:+WATCH}" APP_ARGS=$n timeout 170 ./suite/swiftapp.sh src/work/lab/tests/swiftui/measure.swift "end 60" alive > "$S/measure-$tag-$a-$n.txt" 2>&1 ) &
done; done; wait
for a in ${ARCHS:-arm64 x86_64}; do echo "## $a"; for n; do grep -h ' rows: \|ended\|still' "$S/measure-$tag-$a-$n.txt" | grep -v 'ended with 0' | sed 's/^ *//'; done; done
