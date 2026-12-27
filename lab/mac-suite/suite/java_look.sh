#!/bin/bash
# java_look.sh WORD...: see java_look.py.
. /suite/plain.sh
exec python3 -B /suite/java_look.py "$@"
