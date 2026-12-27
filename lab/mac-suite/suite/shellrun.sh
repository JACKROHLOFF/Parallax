#!/bin/bash
# shellrun.sh COMMAND...: see shellrun.py.
. /suite/plain.sh
exec python3 -B /suite/shellrun.py "$@"
