#!/bin/bash
# limit_check.sh: is every process of the sandbox, darlingserver included, under its memory limit? See limit_check.py.
. /suite/plain.sh
exec python3 -B /suite/limit_check.py "$@"
