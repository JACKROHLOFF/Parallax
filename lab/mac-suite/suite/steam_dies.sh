#!/bin/bash
# steam_dies.sh: how Steam's main program ends, from an already updated Steam. A diagnosis, about 50 seconds.
. /suite/plain.sh
exec python3 -B /suite/steam_dies.py
