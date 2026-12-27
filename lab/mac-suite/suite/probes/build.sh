#!/usr/bin/env bash
# build.sh DARLING SOURCE OUT: the Mac probes, with Darling's own headers and libraries and the pinned LLVM. No Apple SDK.
set -euo pipefail
root=$(readlink -f "$1")/opt/libexec/darling source=$2 out=$3 here=$(cd "$(dirname "$0")" && pwd)
sdk=$source/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk
clang=$(ls -d /nix/store/*-clang-21.1.8 | head -1)/bin/clang res=$(ls -d /nix/store/*-clang-21.1.8-lib | head -1)/lib/clang/21/include
ld=$(ls /nix/store/*-lld-2*/bin/ld64.lld | tail -1) tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir -p "$out"
for a in arm64 x86_64; do
  for f in spawn.c channels.c surface.m metal.m; do
    n=${f%.*}
    "$clang" --target=$a-apple-macos11 -isysroot "$sdk" -nostdinc -isystem "$res" -isystem "$sdk/usr/include" -F "$sdk/System/Library/Frameworks" -I "$source/framework-include" \
      -O1 -w -fblocks -c "$here/$f" -o "$tmp/$n.o"
    libs=(-lSystem); [[ $f == *.m ]] && libs+=(-lobjc -framework CoreFoundation -framework Foundation -framework IOSurface)
    [[ $n == metal ]] && libs+=(-framework Metal)
    "$ld" -w -arch $a -platform_version macos 11.0 11.0 -syslibroot "$root" -F "$root/System/Library/Frameworks" "${libs[@]}" "$tmp/$n.o" -o "$out/$n-$a"
  done
done
