#!/bin/bash
# unpack.sh TOKEN: an app of the farm, unpacked as for a run in Darling, to stdout as a tar archive (TOKEN/NAME.app), so that a genuine macOS (reference.py) gets the very same files. In the lab.
# FARM_LIST=FILE ("pin.py list arm64 FILE"): the versions of pins.json instead of today's.
export LAB=${LAB:-/srv/lab} LIMIT_MB=${LIMIT_MB:-700} FETCH_SECONDS=${FETCH_SECONDS:-400}; source "$LAB/cloud-env.sh" > /dev/null; cd "$LAB" || exit 1
"$LAB/tools/bin/python3" - "$1" >&2 <<'P'
import json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, os.environ["LAB"] + "/src/work/lab/farm")
os.environ.setdefault("SEVENZIP", subprocess.run(["nix", "build", "--impure", "--no-link", "--print-out-paths", "--expr", f"(import {os.environ['MACLAB_NIXPKGS']} {{}})._7zz"], capture_output=True, text=True).stdout.strip() + "/bin/7zz")
token = sys.argv.pop(1)
import farm
if not os.environ.get("FARM_LIST") and not (farm.FARM / "list.json").exists(): farm.listing()
farm.fetch(token, farm.listed()[token], Path(os.environ["LAB"]) / "apps/reference")
P
[[ -d apps/reference/$1/app ]] || exit 1
tar cf - -C apps/reference --transform "s,^$1/app,$1," "$1/app"; rm -rf "apps/reference/${1:?}"
