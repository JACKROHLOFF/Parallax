#!/bin/bash
# lay.sh: lays everything that is built (devbuild) into ${PARTS:-$LAB/parts-dev}, without building or testing. try.sh does all three.
# What the factory wrote is then put back into the libraries that were laid (ours.sh).
export LAB=${LAB:-/srv/lab}
source "$LAB/cloud-env.sh"; export R
cd "$LAB" || exit 1
parts=${PARTS:-$LAB/parts-dev}
PACKAGE=$(readlink -f builds/all95-lab/darling) tools/bin/python3 "$R/lab/mac-suite/tools/lay_built.py" "$LAB/devbuild" "$parts" | grep -v 'a stand-in'
# The engines under SwiftUI have no place in the package's list: a new SwiftUI on an old engine crashes in every window
for engine in libOpenRenderBox.dylib libOpenAttributeGraph.dylib; do
  new=devbuild/src/external/swift/$engine to=$parts/libexec/darling/usr/lib/$engine
  [[ -f $new && -f $to ]] && ! cmp -s "$new" "$to" && install -m 755 "$new" "$to.new" && mv "$to.new" "$to" && echo "engine laid: $engine"
done
chown -R lab "$parts"
bash "$R/lab/cloud/ours.sh" "$parts"
chown -R lab "$parts"
