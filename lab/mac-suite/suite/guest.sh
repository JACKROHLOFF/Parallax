#!/bin/bash
# guest.sh [NAME=VALUE...] PROGRAM [ARG...]: see guest.py. In the lab: cloud/guest.sh.
. /suite/plain.sh
exec python3 -B /suite/guest.py "$@"
