#!/usr/bin/env bash
# mactest.sh FILE...: build Darling's own guest tests (tests/*.c, *.m) and run each in the sandbox, for both processors (ARCHS). SDKS: the macOS versions that they say they were built for (11.0). BUILD, MACLAB_PARTS as in debug.sh.
# TEST_ENV="NAME=VALUE ...": settings for the tests (WAYLAND_DEBUG=1: every word with the window system). TEST_ARGS, TEST_LIMIT, TEST_LINES, SCREEN, SCREEN_SCALE, WATCH as in mactest_run.py. All tests at once: ../tools/alltests.py.
set -uo pipefail
L=$(cd "$(dirname "$0")/.." && pwd -P); export GUEST_ROOT=$(readlink -f "$BUILD/darling")/opt/libexec/darling
out=$L/probes/tests-$$; mkdir -p "$out"; trap 'rm -rf "$out"' EXIT
for f; do for a in ${ARCHS:-arm64 x86_64}; do for k in ${SDKS:-11.0}; do
  n=$(basename "${f%.*}")-${SDKS:+$k-}$a; "$L/suite/guest_build.sh" $a "$out/$n" $k "$f" || echo "NOT BUILT $n"
done; done; done
export MACLAB_PASS="${WATCH:+WATCH} ${TEST_ARGS:+TEST_ARGS} ${TEST_ENV:+TEST_ENV} ${TEST_LIMIT:+TEST_LIMIT} ${TEST_LINES:+TEST_LINES} ${FULL:+FULL} ${SCREEN:+SCREEN} ${SCREEN_SCALE:+SCREEN_SCALE} ${PLAIN_FONTS:+PLAIN_FONTS} ${MACLAB_PASS:-}"
LINES_SHOWN=${LINES_SHOWN:-60} "$L/suite/debug.sh" "${RUNNER:-mactest_run.sh}" "/probes/$(basename "$out")"
