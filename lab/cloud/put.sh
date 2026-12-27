#!/bin/bash
# put.sh NAME...: lay freshly built frameworks (Foundation CoreFoundation QuartzCore AppKit CoreGraphics CoreText Onyx2D ...) into $LAB/parts
source "${LAB:-/srv/lab}/cloud-env.sh"; P=$LAB/parts; FW=libexec/darling/System/Library
for n; do
  case $n in
    Foundation) b=src/external/foundation/Foundation at=$FW/Frameworks/Foundation.framework/Versions/C/Foundation;;
    CoreFoundation) b=src/external/corefoundation/CoreFoundation at=$FW/Frameworks/CoreFoundation.framework/Versions/A/CoreFoundation;;
    AppKit) b=src/external/cocotron/AppKit/AppKit at=$FW/Frameworks/AppKit.framework/Versions/C/AppKit;;
    Onyx2D) b=src/external/cocotron/Onyx2D/Onyx2D at=$FW/PrivateFrameworks/Onyx2D.framework/Versions/A/Onyx2D;;
    QuartzCore|CoreGraphics|CoreText) b=src/external/cocotron/$n/$n at=$FW/Frameworks/$n.framework/Versions/A/$n;;
    objc) b=src/external/objc4/runtime/libobjc.A.dylib at=libexec/darling/usr/lib/libobjc.A.dylib;;
    libdispatch) b=src/external/libdispatch/libdispatch.dylib at=libexec/darling/usr/lib/system/libdispatch.dylib;;
    libsystem_kernel) b=src/external/xnu/darling/src/libsystem_kernel/libsystem_kernel.dylib at=libexec/darling/usr/lib/system/libsystem_kernel.dylib;;
    *) b=${n%%=*} at=${n#*=};;
  esac
  [[ -e $BASE/$at || -e $LAB/builds/all95-lab/darling/opt/$at ]] || { echo "no such place $at"; exit 3; }
  install -D "$LAB/devbuild/$b" "$P/$at.new" && mv -f "$P/$at.new" "$P/$at" && echo "$n $(stat -c '%y' "$P/$at" | cut -c12-19)"
done
