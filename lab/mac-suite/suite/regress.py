"""regress.py arm64|x86_64: the cloud's own regression programs (lab/tests), run unchanged in the sandbox, one step each."""
import os, re, subprocess, sys, time
from pathlib import Path
import checks as c, mac
from desktop import OUT, Case, Desktop
arch = sys.argv[1]
desk = Desktop(); case = Case(f"regress-{arch}", desk)
dev = OUT / "dev"; dev.mkdir()
(dev / "tools").symlink_to(os.environ["MACLAB_DEVTOOLS"])
env = {**os.environ, "ARCH": arch, "DARLING_SRC": os.environ["MACLAB_DARLING_SRC"], "DEVDIR": str(dev), "MACDIR": str(OUT / "darling"), "DARLING": str(mac.DARLING), "DPREFIX": str(OUT / "darling")}
# A new Mac folder learns its file types in the background, in about two seconds; a program that asks earlier gets no answers.
subprocess.run([str(mac.DARLING / "bin/darling"), "shell", "/usr/bin/true"], cwd="/", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
types, last, end = OUT / "darling/private/var/db/launchservices.db", -1, time.monotonic() + 30
while time.monotonic() < end:
    size = types.stat().st_size if types.exists() else 0
    if size and size == last:
        break
    last = size
    time.sleep(1.5)
job = subprocess.Popen([sys.executable, "-B", "/source/lab/tests/run.py", *os.environ.get("MACLAB_TESTS", "").split()], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
log = (OUT / "regress.log").open("w")
seen, ended = [], False
for line in job.stdout:
    log.write(line); log.flush()
    if m := re.match(r"(ok  |FAIL) (\w+): (.*)", line):
        seen.append(m[2])

        def said(m=m):
            if m[1] == "FAIL":
                raise c.Wrong(m[3])
            return m[3]
        case.step(m[2], said)
    ended |= line.startswith("All right.") or line.rstrip().endswith("failed")
job.wait()
listing = subprocess.run([sys.executable, "-B", "/source/lab/tests/run.py", "--list"], capture_output=True, text=True).stdout


def whole():
    names = os.environ.get("MACLAB_TESTS", "").split() or [l.split()[0] for l in listing.splitlines() if l.strip()]
    if not names or not ended or sorted(names) != sorted(seen):
        raise c.Invalid(f"the test run is incomplete; missing: {sorted(set(names) - set(seen))}")
    return f"{len(seen)} of {len(names)}"


case.step("every test reported", whole)
mac.stop(); desk.close()
sys.exit(case.state != "PASS")
