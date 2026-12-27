#!/usr/bin/env bash
# guest_build.sh ARCH OUT SDK FILE: builds one of Darling's own guest tests (tests/*.c, *.m) as a Mac program for the processor, that says it was built for macOS SDK.
set -uo pipefail
L=$(cd "$(dirname "$0")/.." && pwd -P); a=$1 out=$2 k=$3 f=$4; root=${GUEST_ROOT:-$(readlink -f "$BUILD/darling")/opt/libexec/darling} source=$L/src/darling-work; sdk=$source/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk
clang=$(ls -d /nix/store/*-clang-21.1.8 | head -1)/bin/clang res=$(ls -d /nix/store/*-clang-21.1.8-lib | head -1)/lib/clang/21/include ld=$(ls /nix/store/*-lld-2*/bin/ld64.lld | tail -1)
# What the test wants to be built with: flags, then the frameworks to link (recipe.py). A companion without main isn't a test.
# DYLIB=1: a library that is loaded into a program (witness.m, views.m), named without its folder.
said=$(python3 -B "$L/suite/recipe.py" "$f" "$root"); code=$?; ((code == 0 || code == 3 && ${DYLIB:-0})) || exit $code
# A test with a line "// SDK: 26.0" is built as with that SDK (macOS looks at it: compat/asked/older.py); SDKS= still decides when it is set.
[[ -z ${SDKS:-} ]] && own=$(grep -m1 -oE '^// SDK: [0-9.]+' "$f") && k=${own##* }
kind=(); [[ -z ${DYLIB:-} ]] || kind=(-dylib -install_name "@rpath/$(basename "$out")")
# WebKit's headers come from its own project; the build of its Swift part puts them together (src/external/swift/overlays/webkit.cmake).
webkit=(); [[ -d $L/devbuild/src/external/swift/webkit-sdk ]] && webkit=(-F "$L/devbuild/src/external/swift/webkit-sdk")
# MORE_LIBS: libraries that the recipe doesn't know, found by the names that were left open (whohas.py; tools/alltests.py asks it).
objc_flags=(${said%%--*}) libs=(-lSystem ${said#*--} ${MORE_LIBS:-})
[[ $f == *.m ]] && libs+=(-lobjc)
# AND=FILE.S: a second source, in assembler, that belongs to it (seam_asm.S).
and=(); [[ -z ${AND:-} ]] || { and=("$out.and.o"); "$clang" --target=$a-apple-macos11 -c "$AND" -o "$out.and.o" || exit 1; }
# GUEST_FLAGS: more flags, to look for headers elsewhere first for example.
"$clang" ${GUEST_FLAGS:-} --target=$a-apple-macos11 -isysroot "$sdk" -nostdinc -isystem "$res" -isystem "$sdk/usr/include" "${webkit[@]}" -F "$sdk/System/Library/Frameworks" -I "$source/framework-include" -O1 -w -fblocks "${objc_flags[@]}" -c "$f" -o "$out.o" &&
"$ld" -w "${kind[@]}" -arch $a -platform_version macos 11.0 "$k" -syslibroot "$root" -F "$root/System/Library/Frameworks" -undefined dynamic_lookup "${libs[@]}" "$out.o" "${and[@]}" -o "$out"
code=$?; rm -f "$out.o" "$out.and.o"; exit $code
