#!/bin/bash
# server_memory.sh MODE [SECONDS] [ARGUMENTS]: how much memory darlingserver takes, see server_memory.py. A diagnosis.
. /suite/plain.sh
exec python3 -B /suite/server_memory.py "$@"
