#!/bin/bash
# first_look.sh APP...: see first_look.py.
. /suite/plain.sh
exec python3 -B /suite/first_look.py "$@"
