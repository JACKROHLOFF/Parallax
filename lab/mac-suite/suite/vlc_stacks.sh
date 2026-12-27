#!/bin/bash
# vlc_stacks.sh: VLC with a film whose name isn't English: what each of its threads waits for. A diagnosis.
. /suite/plain.sh
exec python3 -B /suite/vlc_stacks.py
