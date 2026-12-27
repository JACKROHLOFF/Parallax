#!/bin/bash
# run.sh TREE TEST.m [SOURCE|-IFOLDER|-lLIBRARY]...: runs Objective-C of Darling's frameworks here, on Linux, without Darling: GNUstep's Foundation stands in for Apple's, runner.m and blocks.m for blocks, weak
# references and libdispatch, and the C cores of libdarlingservices are the very ones that go into Darling. TEST.m is an ordinary guest test (its main becomes run_test), so what passes here is the same file that the
# guest runs later. Needs clang, libgnustep-base-dev and libdbus-1-dev or DBUS_INCLUDE (Ubuntu's own packages). VG=1 runs it under valgrind.
# It proves the logic of the code. It proves nothing of what only Darling has: its Foundation, its run loop, AppKit, the guest's paths. hoist.py makes modern classes fit for the old runtime (instance variables outside of the @interface, properties without @synthesize).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P); tree=$(cd "$1" && pwd -P); test=$2; shift 2
out=${OUT:-$(mktemp -d)}; mkdir -p "$out"; name=$(basename "$test" .m); services=${SERVICES:-$here/../libdarlingservices}
. "$here/flags.sh"
sources=(); libraries=(); folders=()
for x; do case $x in -l*) libraries+=("$x") ;; -*) folders+=("$x") ;; *) sources+=("$x") ;; esac; done
for s in "${sources[@]}"; do case $s in */src/*) folders+=(-I"${s%/src/*}/include" -I"$(dirname "$s")") ;; esac; done
own=(); for x in "${folders[@]}"; do case $x in -I$tree/src/*/include|-I$here/standin/*) own+=("${x#-I}") ;; esac; done
rm -rf "$out/hoisted"; mapfile -t sources < <(python3 "$here/hoist.py" "$out/hoisted" "${own[@]}" -- "${sources[@]}"); folders=(-I"$out/hoisted/include" -I"$out/hoisted/src" "${folders[@]}")
objects=()
one -include "$here/shim/prefix.h" -Dmain=run_test -c "$test" -o "$out/$name.o"; objects+=("$out/$name.o")
for s in "${sources[@]}" "$here/runner.m" "$here/blocks.m"; do o=$out/$(basename "$s").o; case $s in *.m) one -include "$here/shim/prefix.h" -c "$s" -o "$o" ;; *) one -c "$s" -o "$o" ;; esac; objects+=("$o"); done
for s in "$services"/svc_*.c "$services"/generated/svc_*.c "$tree/src/libdarlingdbus/darling_dbus.c"; do o=$out/$(basename "$s").o; [[ $o -nt $s ]] || one -w -O2 -c "$s" -o "$o"; objects+=("$o"); done
clang -o "$out/$name" "${objects[@]}" -L"$gcc" -lgnustep-base -lobjc -lpthread -lm -ldl "${libraries[@]}"
[[ -z ${BUILD_ONLY:-} ]] || { echo "$out/$name"; exit; }
timeout "${LIMIT:-60}" ${VG:+valgrind -q --leak-check=no --error-exitcode=9} "$out/$name"
