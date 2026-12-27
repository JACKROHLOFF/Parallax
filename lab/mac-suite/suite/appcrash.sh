#!/bin/bash
# appcrash.sh APP: see appcrash.py.
. /suite/plain.sh
exec python3 -B /suite/appcrash.py "$@"
