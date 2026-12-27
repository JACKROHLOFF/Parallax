#!/bin/bash
# cycle.sh PARTS [--dry] [--tests N] [--apps NAME,...]: one round of work, see mac-suite/tools/cycle.py
source "${LAB:-/srv/lab}/cloud-env.sh"; cd "$LAB" || exit 1
exec python3 "$R/lab/mac-suite/tools/cycle.py" "$@"
