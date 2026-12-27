#!/usr/bin/env bash
# sut_run.sh TARGET...: runs the programs that sut_build.sh made and sums up what failed. TEST_ARGS: for the test library (--filter NAME, --skip NAME).
. "$(dirname "$0")/env.sh"; export MACLAB_PARTS=$LAB/probes/swiftui-testable/parts TEST_ARGS=${TEST_ARGS:---no-parallel --skip withTemporaryPath} TEST_LIMIT=${TEST_LIMIT:-70} TEST_LINES=${TEST_LINES:-6000} LINES_SHOWN=7000 WIDTH_SHOWN=600 MACLAB_PASS="TEST_ARGS TEST_LIMIT TEST_LINES ${PASS:-}"
for t; do (LIMIT=${LIMIT:-100} timeout 170 ./suite/debug.sh mactest_run.sh "/probes/sut-$t" > "$S/ran-$t.txt" 2>&1) & done; wait
for t; do f=$S/ran-$t.txt; echo "== $t: $(grep -c '✔ Test .* passed' "$f") passed, $(grep -c '✘ Test [^r].* failed after' "$f") failed, $(grep -c '➜ Test' "$f") skipped; $(grep -a 'Test run with' "$f" | tail -1 | cut -c1-160)"
  grep -q 'Test run with' "$f" || { echo "   it ended early:"; tail -${TAIL:-14} "$f" | cut -c1-220; }; done
