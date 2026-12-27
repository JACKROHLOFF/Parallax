#!/bin/bash
# iridium_checks.sh [NAME...]: indium's own checks of its shader translator that need no graphics device (add_iridium_check in its test/CMakeLists.txt), built and run on
# this computer against the source in the lab. Only what changed is built again; from nothing it takes about a minute. The rest of its tests need a Vulkan device: see
# test/README there. INDIUM=… WORK=… checks another copy, for a comparison.
set -euo pipefail
: "${LAB:?}"
here=$(cd "$(dirname "$0")" && pwd)
export INDIUM=${INDIUM:-$LAB/src/darling-work/src/external/metal/deps/indium}
export WORK=${WORK:-$LAB/scratch/iridium-checks}
mkdir -p "$WORK"
exec python3 -B "$here/iridium_checks.py" "$@"
