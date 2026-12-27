"""Does the sandbox's memory limit, RAM and swap, hold for all of it, darlingserver included? Starts Darling and prints which cgroup each process is in."""
import collections, os, subprocess
from pathlib import Path
D = os.environ["MACLAB_DARLING"] + "/bin/darling"; env = {**os.environ, "DPREFIX": "/run-folder/mac-1"}
subprocess.run([D, "shell", "/bin/echo", "started"], env=env, cwd="/", check=True, stdin=subprocess.DEVNULL)
groups, server = collections.Counter(), None
for p in Path("/proc").glob("[0-9]*"):
    try: g, name = (p / "cgroup").read_text().strip(), (p / "comm").read_text().strip()
    except OSError: continue
    groups[g] += 1
    if name.startswith("darlingserver"): server = g
print("GOOD" if len(groups) == 1 and server in groups else "BAD", dict(groups), "darlingserver:", server, flush=True)
subprocess.run([D, "shell", "/bin/sleep", "3"], env=env, cwd="/", stdin=subprocess.DEVNULL); subprocess.run([D, "shutdown"], env=env)
