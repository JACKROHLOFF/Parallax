"""guest.py [NAME=VALUE...] PROGRAM [ARG...]: one program of ours in Darling, with a hidden desktop (NO_DESKTOP=1: without). Paths of the lab are given as they are; they're translated for the Mac side.
What it says goes to said.txt in the run folder; what it writes to $OUT (a folder) ends up beside it. The last line tells how it ended and how long it took."""
import os, subprocess, sys, time
from pathlib import Path
import mac
from desktop import OUT
args = sys.argv[1:]
desk = None
if not os.environ.get("NO_DESKTOP"):
    from desktop import Desktop
    desk = Desktop(scale=int(os.environ.get("SCREEN_SCALE") or 1))
out = OUT / "out"
out.mkdir(exist_ok=True)
out.chmod(0o777)
translate = lambda a: mac.guest(Path(a)) if a.startswith(("/probes/", "/run-folder/", "/suite/", "/source/")) else a
env = []
while args and "=" in args[0].split("/")[0]:
    name, value = args.pop(0).split("=", 1)
    env.append(f"{name}={translate(value.replace('$OUT', str(out)))}")
args = [translate(a.replace("$OUT", str(out))) for a in args]
darling = [str(mac.DARLING / "bin/darling"), "shell"]
subprocess.run([*darling, "/usr/bin/true"], cwd="/", stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
begin = time.monotonic()
errors = open(OUT / "errors.txt", "wb") if os.environ.get("ERRORS_APART") else subprocess.STDOUT
with open(OUT / "said.txt", "wb") as said:
    try:
        code = subprocess.run([*darling, "/usr/bin/env", *env, *args], cwd="/", stdin=subprocess.DEVNULL, stdout=said, stderr=errors, timeout=float(os.environ.get("SECONDS_MOST", "60"))).returncode
    except subprocess.TimeoutExpired:
        code = "nothing: it was stopped"
    said.write(f"ended with {code} after {time.monotonic() - begin:.1f} s\n".encode())
if desk and os.environ.get("PHOTO"):
    desk.photo("photo")
mac.stop()
if desk:
    desk.close()
