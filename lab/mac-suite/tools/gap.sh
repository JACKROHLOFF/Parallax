. "$(dirname "$0")/env.sh"; export PATH=$PATH:$PWD/devtools/bin; R=$(readlink -f builds/f18d89ed/darling)/opt/libexec/darling
mapfile -t A < $T/swapps.txt
OVERLAY=$PWD/devparts ARCH=arm64 DETAIL=SwiftUI DEMANGLE=$PWD/swift-compiler/usr/bin/swift-demangle python3 suite/swiftgap.py $R "${A[@]}" > $S/gap2.txt 2>&1
