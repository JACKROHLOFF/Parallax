#!/bin/bash
# orb.sh: builds the two engines under SwiftUI, what draws (OpenRenderBox) and what works out what depends on what (OpenAttributeGraph), and lays them into ${PARTS:-$LAB/parts-dev}: seconds, where SwiftUI takes
# minutes. swiftui.py calls it by itself when their source is newer than what was built.
export LAB=${LAB:-/srv/lab}
source "$LAB/cloud-env.sh"; export R BUILD=${BUILD:-$LAB/builds/all95-lab} ARCH=${ARCH:-$(uname -m | sed s/aarch64/arm64/)}
engines=(libOpenRenderBox.dylib libOpenAttributeGraph.dylib)
bash "$R/lab/cloud/dev.sh" orb "${engines[@]/#/src/external/swift/}"
grep -E " error: |build ended [^0]" "$LAB/scratch/dev-orb.log" | sort -u | cut -c1-300 | head -20
grep -q "build ended 0" "$LAB/scratch/dev-orb.log" || exit 1
for engine in "${engines[@]}"; do
  to=${PARTS:-$LAB/parts-dev}/libexec/darling/usr/lib/$engine
  # not written over: other folders of parts may be hard links to the old one
  install -m 755 -o lab "$LAB/devbuild/src/external/swift/$engine" "$to.new" && mv "$to.new" "$to"
done
touch "$LAB/scratch/engines-laid"
