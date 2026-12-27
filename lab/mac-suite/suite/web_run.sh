#!/bin/bash
# web_run.sh FOLDER: see webtests/webtests.py. FOLDER, in /apps/webtests, holds the program and one list of tests; what it says goes to the run's folder.
. /suite/plain.sh
exec python3 -B /suite/web_run.py "$@"
