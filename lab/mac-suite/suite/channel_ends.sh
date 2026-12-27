#!/bin/bash
# channel_ends.sh ENDING [SECONDS] [LANES]: does darlingserver outlive programs that end while they wait, see channel_ends.py. A diagnosis.
. /suite/plain.sh
exec python3 -B /suite/channel_ends.py "$@"
