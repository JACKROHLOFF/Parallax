#!/usr/bin/env bash
# swifttest.sh FILE.swift...: like mactest.sh, for Swift programs that check themselves and end with 0 or 1.
set -uo pipefail
L=$(cd "$(dirname "$0")/.." && pwd -P); out=$L/probes/tests-$$; mkdir -p "$out"; trap 'rm -rf "$out"' EXIT
for f; do for a in ${ARCHS:-arm64 x86_64}; do "$L/suite/swiftbuild_one.sh" $a "$out/$(basename "$f" .swift)-$a" "$f" || echo "NOT BUILT $f $a"; done; done
# The settings of mactest.sh hold for Swift programs too
export MACLAB_PASS="${WATCH:+WATCH} ${TEST_ARGS:+TEST_ARGS} ${TEST_ENV:+TEST_ENV} ${TEST_LIMIT:+TEST_LIMIT} ${TEST_LINES:+TEST_LINES} ${FULL:+FULL} ${SCREEN:+SCREEN} ${SCREEN_SCALE:+SCREEN_SCALE} ${PLAIN_FONTS:+PLAIN_FONTS} ${MACLAB_PASS:-}"
LINES_SHOWN=${LINES_SHOWN:-60} "$L/suite/debug.sh" "${RUNNER:-mactest_run.sh}" "/probes/$(basename "$out")"
