#!/bin/bash
. /suite/plain.sh
exec python3 -B /suite/drive.py "$@"
