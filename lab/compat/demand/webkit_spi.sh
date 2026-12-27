#!/bin/bash
# webkit_spi.sh: a small checkout of WebKit's source ($LAB/webkit-spi), what Darling's WebKit sends that nobody answers, and webkit_spi.py's list of it. PARTS=folder: built parts that count too.
source "${LAB:-/srv/lab}/cloud-env.sh"; cd "$LAB" || exit 1
if [[ ! -e webkit-spi/Source/WebKit/WebProcess/WebPage/RemoteLayerTree/PlatformCAAnimationRemote.mm ]]; then
  # The version that Darling ships (factory/swift/donors.sh has the same), with every Objective-C++ file: 23 MB.
  rm -rf webkit-spi; git clone -q --filter=blob:none --no-checkout --sparse https://github.com/darlinghq/darling-webkit.git webkit-spi
  git -C webkit-spi sparse-checkout set --no-cone '/Source/**/spi/**/*.h' '/Source/WebKit/**/*.mm' '/Source/WebCore/platform/**/*.mm' '/Source/WebCore/page/**/*.mm' \
    /Source/WebCore/{editing,loader,accessibility}/{mac,cocoa}/'*' /Source/WebKitLegacy/mac/'**' /Source/WebCore/PAL/pal/'**/*.mm'
  git -C webkit-spi checkout -q 79bbb2c3faadabff48f56340b804a162698c2ac4
fi
d=$(readlink -f builds/all95-lab/darling/opt/libexec/darling) w=$(readlink -f builds/all95-lab/darling/opt/libexec/darling)/System/Library/Frameworks/WebKit.framework/Versions/A
FILE="$w/WebKit:$w/Frameworks/WebCore.framework/Versions/A/WebCore:$w/Frameworks/WebKitLegacy.framework/Versions/A/WebKitLegacy" HEADERS=src/darling-work/framework-include \
  python3 -I "$R/lab/compat/demand/methods.py" farm/needs "$d" ${PARTS:+"$PARTS/libexec/darling"} > scratch/webkit-sent.txt 2>/dev/null
exec python3 -I "$R/lab/compat/demand/webkit_spi.py" webkit-spi scratch/webkit-sent.txt
