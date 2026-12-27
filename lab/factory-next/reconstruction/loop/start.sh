#!/bin/bash
# start.sh NAME [PARTS]: from a complete Darling (cloud/from-source-whole.sh: LAB/parts-whole) to a working laboratory: the web engine, the first version, the queue with its idle plan. After a machine was stopped: cloud/wake.sh, then start.sh again.
# The web engine comes from Darling's own nightly (cloud/web-engine.sh; host objectstorage.eu-frankfurt-1.oraclecloud.com). Without it apps with a web view die, which says nothing about Darling.
set -euo pipefail
export LAB=${LAB:-/srv/lab} FARM_LIST=${FARM_LIST:-${LAB:-/srv/lab}/farm/pinned.json}; here=$(cd "$(dirname "$0")" && pwd -P); cd "$here/.."; name=${1:?a name for the version}; parts=${2:-$LAB/parts-whole}
if [[ ! -d $LAB/loop/versions/$name ]]; then
  if [[ -d $LAB/builds/nightly-darling ]]; then bash ../../cloud/web-engine.sh "$parts"; else echo "WITHOUT the web engine"; fi
  python3 -B loop/trial.py begin "$name" "$parts"; echo "$name" > "$LAB/loop/newest"
fi
mkdir -p "$LAB/loop/foreman"; [[ -e $LAB/loop/asked ]] || cp learned/attempts-1/asked "$LAB/loop/asked"  # the owner's limit is counted there
python3 -B - "$name" <<'P'
import json, os, sys; from pathlib import Path
L = Path(os.environ["LAB"]); u = json.load(open("loop/unseen.json")); pins = json.load(open(os.environ["FARM_LIST"])); f = L / "loop/stopped-apps.json"
stop = [a for a in (json.load(open(f)) if f.exists() else []) if a in pins and a not in u["sealed"]]; known = [a for k in ("shown", "known") for a in u[k] if a in pins and a not in stop]; sealed = [a for a in u["sealed"] if a in pins]
again = lambda apps, n: {"kind": "again", "version": sys.argv[1], "apps": apps, "n": n}  # first what stops somewhere, then a base that the judge can lean on
(L / "loop/foreman/idle.json").write_text(json.dumps([again(stop, 3), again(known, 4), again(sealed, 3), again(known, 16)])); print(len(stop), "unfamiliar,", len(known), "known,", len(sealed), "sealed")
P
if python3 -B loop/foreman.py look | grep -q '^at work'; then echo "the queue works already"; else setsid nohup python3 -B loop/foreman.py serve >> "$LAB/loop/foreman/serve.log" 2>&1 < /dev/null & sleep 2; echo "queue begins"; fi
