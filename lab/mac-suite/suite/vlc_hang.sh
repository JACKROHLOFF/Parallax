#!/bin/bash
# vlc_hang.sh [APP] [STARTS] [LOAD]: start VLC with a film again and again until a start sticks, then what each thread waits for. A diagnosis.
. /suite/plain.sh
exec python3 -B /suite/vlc_hang.py "$@"
