#!/bin/bash
# b.sh FILE NAME [flags]: builds one test with clang/ld for RT (default the command-line build). Flags: -framework X, -I...
f=$1 n=$2; shift 2; LAB=/srv/lab; RT=${RT:-$LAB/rt/cli}; SRC=${SRC:-$LAB/src/darling-work}; root=$RT/libexec/darling; sdk=$SRC/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk
clang=$(ls -d /nix/store/*-clang-21.1.8/bin/clang | head -1) res=$(ls -d /nix/store/*-clang-21.1.8-lib/lib/clang/21/include | head -1) ld=$(ls /nix/store/*-lld-21*/bin/ld64.lld | head -1)
cf=() lf=(-lSystem); while (($#)); do case $1 in -framework) lf+=(-framework "$2"); shift ;; -l*) lf+=("$1") ;; *) cf+=("$1") ;; esac; shift; done; [[ $f == *.m ]] && lf+=(-lobjc -framework Foundation)
o=$LAB/bugs/t/bin/$n; "$clang" --target=x86_64-apple-macos${MIN:-11} -isysroot "$sdk" -nostdinc -isystem "$res" -isystem "$sdk/usr/include" -F "$sdk/System/Library/Frameworks" -I "$SRC/framework-include" -O1 -g -w -fblocks "${cf[@]}" -c "$f" -o "$o.o" && "$ld" -w -arch x86_64 -platform_version macos ${MIN:-11}.0 ${SDKV:-14.0} -syslibroot "$root" -F "$root/System/Library/Frameworks" -undefined dynamic_lookup "${lf[@]}" "$o.o" -o "$o"
