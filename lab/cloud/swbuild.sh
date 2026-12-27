#!/bin/bash
# The tool itself is in the repository.
source "${LAB:-/srv/lab}/cloud-env.sh"; export LAB
exec python3 "$R/lab/mac-suite/tools/swbuild.py" "$@"
