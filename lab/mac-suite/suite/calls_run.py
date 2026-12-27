"""See calls.sh: runs FOLDER/GROUP-ARCH over FOLDER/GROUP.cases under Darling with a hidden desktop; results in FOLDER's twin on the run folder."""
import os, subprocess, sys, time
from pathlib import Path
import mac
from desktop import Desktop
folder, *groups = sys.argv[1:]
desk = Desktop(scale=int(os.environ.get("SCREEN_SCALE") or 2))
darling = [str(mac.DARLING / "bin/darling"), "shell"]
subprocess.run([*darling, "/usr/bin/true"], cwd="/", stdin=subprocess.DEVNULL, capture_output=True, timeout=60); time.sleep(1)
for g in groups:
    group = g.rsplit("-", 1)[0]
    env = os.environ | {"GUEST_CASES": mac.guest(Path(folder) / f"{group}.cases")}
    subprocess.run([sys.executable, "-B", "/source/lab/compat/calls/drive.py", mac.guest(Path(folder) / g), str(Path(folder) / f"{group}.cases"), f"/run-folder/{g}.tsv", *darling], env=env)
mac.stop(); desk.close()
