#!/bin/bash
# build-mac.sh FOLDER: the recorder and its test for genuine macOS, one file for each processor. In the lab, build.sh does the same against Darling.
set -e; cd "$(dirname "$0")"; to=$1; mkdir -p "$to"
for a in arm64 x86_64; do
  o=(-arch "$a" -mmacosx-version-min=11.0 -O1 -fno-objc-arc -Wall -Wno-deprecated-declarations -Wno-unused-function)
  xcrun clang "${o[@]}" -dynamiclib -framework Foundation -o "$to/seam-$a.dylib" seam.m seam_asm.S
  xcrun clang "${o[@]}" -framework Foundation -o "$to/test-$a" test_seam.m
  xcrun clang "${o[@]}" -o "$to/with-$a" with.c
done
