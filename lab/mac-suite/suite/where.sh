#!/bin/bash
# where.sh APP [SECONDS]: see where.py.
. /suite/plain.sh
exec python3 -B /suite/where.py "$@"
