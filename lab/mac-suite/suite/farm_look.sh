#!/bin/bash
# farm_look.sh APP...: see farm_look.py.
. /suite/plain.sh
exec python3 -B /suite/farm_look.py "$@"
