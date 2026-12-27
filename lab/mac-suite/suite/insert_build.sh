#!/usr/bin/env bash
# insert_build.sh NAME...: build suite/NAME.m as a library that can be loaded into an app (probes/NAME.dylib, both processors); drive.py loads it with WATCH=NAME.
set -euo pipefail
L=$(cd "$(dirname "$0")/.." && pwd); root=$(readlink -f "$BUILD/darling")/opt/libexec/darling source=$L/src/darling-work; sdk=$source/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk
clang=$(ls -d /nix/store/*-clang-21.1.8 | head -1)/bin/clang res=$(ls -d /nix/store/*-clang-21.1.8-lib | head -1)/lib/clang/21/include ld=$(ls /nix/store/*-lld-2*/bin/ld64.lld | tail -1) lipo=$(ls /nix/store/*-llvm-21*/bin/llvm-lipo | head -1)
for n; do for a in arm64 x86_64; do
  "$clang" --target=$a-apple-macos11 -isysroot "$sdk" -nostdinc -isystem "$res" -isystem "$sdk/usr/include" -F "$sdk/System/Library/Frameworks" -I "$source/framework-include" -O1 -w -fblocks -c "$L/suite/$n.m" -o "$L/probes/$n.$a.o"
  "$ld" -w -dylib -arch $a -platform_version macos 11.0 11.0 -syslibroot "$root" -F "$root/System/Library/Frameworks" -undefined dynamic_lookup -install_name "/tmp/$n.dylib" -lSystem -lobjc -framework Foundation -framework CoreFoundation "$L/probes/$n.$a.o" -o "$L/probes/$n.$a.dylib"; rm "$L/probes/$n.$a.o"
done; "$lipo" -create "$L/probes/$n.arm64.dylib" "$L/probes/$n.x86_64.dylib" -output "$L/probes/$n.dylib"; rm "$L/probes/$n."{arm64,x86_64}.dylib; done
