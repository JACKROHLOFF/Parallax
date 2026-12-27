#!/bin/bash
# check.sh FILE...: compiles guest tests for Intel against Darling's own headers. Nothing is linked or run. N=lines of messages shown
T=/srv/work/src/tree; K=$T/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk; bad=0
for f in "$@"; do for a in x86_64; do o=$(mktemp)
clang -target $a-apple-macos11 -x objective-c -fblocks -fsyntax-only -nostdinc -Wall -Wno-deprecated-declarations -Wno-undef-prefix -Werror=objc-method-access ${EXTRA:-} \
 -isystem $(clang -print-resource-dir)/include -isystem $K/usr/include -isystem $T/framework-include -iframework $K/System/Library/Frameworks "$f" > $o 2>&1; rc=$?; grep -vE "^In file included" $o | head -${N:-15}; rm -f $o; echo "$a $(basename $f) rc=$rc"; ((rc)) && bad=1; done; done; exit $bad
