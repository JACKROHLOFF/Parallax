"""See corelibs.sh: runs FOLDER/DarwinCompatibilityTests.app in JOBS shares at a time; results in /run-folder/corelibs.tsv."""
import os, subprocess, sys, time
from pathlib import Path
import mac
from desktop import Desktop
app = Path(sys.argv[1]) / "DarwinCompatibilityTests.app/Contents/MacOS/DarwinCompatibilityTests"
desk = Desktop(scale=1)
darling = [str(mac.DARLING / "bin/darling"), "shell"]
subprocess.run([*darling, "/usr/bin/true"], cwd="/", stdin=subprocess.DEVNULL, capture_output=True, timeout=60); time.sleep(1)
jobs = int(os.environ.get("JOBS") or 4)
passed = {k: os.environ[k] for k in ("ONLY", "TEST_LIMIT") if os.environ.get(k)}
procs = []
for i in range(jobs):
    words = [f"{k}={v}" for k, v in (passed | {"SHARE": f"{i}/{jobs}"}).items()]
    out = open(f"/run-folder/share{i}.txt", "wb")
    procs.append(subprocess.Popen([*darling, "/usr/bin/env", *words, mac.guest(app)], cwd="/", stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT))
for p in procs:
    p.wait()
lines = [l for i in range(jobs) for l in Path(f"/run-folder/share{i}.txt").read_text(errors="replace").splitlines()]
kinds = ("PASS", "FAIL", "SKIP", "CRASH", "HANGS", "ENDED")
results = sorted(l for l in lines if l.split("\t")[0] in kinds)
Path("/run-folder/corelibs.tsv").write_text("\n".join(results) + "\n")
Path("/run-folder/corelibs-said.txt").write_text("\n".join(l for l in lines if l.split("\t")[0] not in kinds) + "\n")
print(" ".join(f"{k} {sum(l.startswith(k) for l in results)}" for k in kinds), f"; shares finished: {sum(l.startswith('FINISHED') for l in lines)} of {jobs}")
mac.stop(); desk.close()
