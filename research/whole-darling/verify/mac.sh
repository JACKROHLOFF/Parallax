#!/bin/bash
# What does macOS say to the tests that the patches bring along? A test that a Mac fails is wrong about macOS, whatever Darling does with it.
#
#   mac.sh [RUNS]      each test RUNS times (5) on each architecture; needs Xcode, or its command line tools for all but number 7
#
# Changes nothing outside of a temporary folder, and opens no window.
set -u
runs=${1:-5} here=$(cd "$(dirname "$0")" && pwd) work=$(mktemp -d); trap 'rm -rf "$work"' EXIT; failed=0
echo "macOS $(sw_vers -productVersion) ($(sw_vers -buildVersion)), $(uname -m), $(clang --version | head -1)"

# the files that the patches add, and nothing else
git -C "$work" init -q
. "$here/variants.sh"
for n in 1 2 3 4 5 7 9; do patch=$(change $n); git -C "$work" apply --include='*/tests/*' --include='tests/*' "$patch"; done
model=$work/Model.momd
git -C "$work" apply "$here/model.patch" && xcrun momc "$work/tests/coredata-compiled-model/Model.xcdatamodeld" "$model" > /dev/null 2>&1 || model=

try() { # NUMBER SOURCE [ARGUMENT]
    for arch in arm64 x86_64; do
        [ "$arch" = arm64 ] && [ "$(uname -m)" != arm64 ] && continue
        program=$work/$1-$arch passed=0
        clang -w -arch $arch -framework Foundation -framework AppKit -framework CoreData -o "$program" "$work/$2" || { echo "number $1, $arch: doesn't build"; failed=1; continue; }
        for ((i = 0; i < runs; i++)); do
            perl -e 'alarm 60; exec @ARGV' "$program" ${3:+"$3"} > "$work/out" 2>&1 && passed=$((passed + 1)) || sed 's/^/    /' "$work/out"
        done
        echo "number $1, $arch: passed $passed of $runs"; [ $passed = "$runs" ] || failed=1
    done
}
try 1 darling/tests/signal-thread-port.c
try 2 darling/tests/thread-exit-resources.c
try 3 darling/tests/sysv-shared-memory.c
try 4 tests/appkit-document-init-other-object.m
try 5 tests/appkit-menu-freed-by-its-action.m
if [ -n "$model" ]; then try 7 tests/coredata-container-versioned-model.m "$model"; else echo "number 7: not tried, momc is missing"; fi
try 9 tests/nsstring-replace-invalid-pattern.m

# Number 6 has no test for macOS: four first lines, and what the interpreter is given.
printf '#include <stdio.h>\nint main(int c, char** v) { for (int i = 1; i < c; i++) printf("[%%s]", v[i]); return 0; }\n' > "$work/show.c"; clang -o "$work/show" "$work/show.c"
line() { # FIRST-LINE EXPECTED
    printf '%s\n' "$1" > "$work/script"; chmod +x "$work/script"; got=$("$work/script" tail)
    if [ "$got" = "$2" ]; then echo "number 6: passed: ${1//$work/...}"; else echo "number 6: FAILED: ${1//$work/...}: $got"; failed=1; fi
}
line "#!$work/show" "[$work/script][tail]"
line "#! $work/show -a"$'\t'"-b  -c" "[-a][-b][-c][$work/script][tail]"
line "#!$work/show # comment" "[$work/script][tail]"
line "#!/usr/bin/env $work/show -e" "[-e][$work/script][tail]"
exit $failed
